from django.test import TestCase

from housing.models import Allocation
from housing.selectors.availability import balance, percent, room_balances, summarize
from housing.selectors.board import board
from housing.selectors.directory import stays, students
from housing.services.allocations import assign, check_out, transfer
from housing.tests.factory import FIXTURE, load_fixture, make_admin


class ReferenceContractTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = make_admin()
        cls.data = load_fixture(actor=cls.actor)
        cls.mh = cls.data["hostels"]["MH"]
        cls.room204 = cls.data["rooms"][("MH", "204")]
        cls.room208 = cls.data["rooms"][("MH", "208")]
        cls.kavya = cls.data["students"]["ST-26-042"]

    def test_percent(self):
        self.assertEqual(
            [percent(29, 44), percent(1, 8), percent(5, 8), percent(0, 0), percent(0, 7)],
            [66, 13, 63, None, 0],
        )

    def test_floor_summary_and_room_balance(self):
        meta = summarize(room_balances().filter(hostel_id=self.mh.pk, floor=2))
        self.assertEqual(meta["status_counts"]["available"], 7)
        self.assertEqual(meta["status_counts"]["full"], 4)
        self.assertEqual(meta["status_counts"]["maintenance"], 1)
        summary = meta["summary"]
        self.assertEqual(summary["room_count"], 12)
        self.assertEqual(summary["physical_beds"], 48)
        self.assertEqual(summary["usable_beds"], 44)
        self.assertEqual(summary["occupied_beds"], 29)
        self.assertEqual(summary["available_beds"], 15)
        self.assertEqual(summary["closed_beds"], 4)
        self.assertEqual(summary["occupancy_percent"], 66)
        self.assertEqual(balance(room_balances().get(pk=self.room204.pk))["available"], 1)
        closed = balance(room_balances().get(number="211"))
        self.assertEqual((closed["occupied"], closed["available"], closed["status"]), (0, 0, "maintenance"))

    def test_board_filter_keeps_floor_totals(self):
        meta, rows = board(hostel_id=self.mh.pk, floor=2, status="available", q="204")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["number"], "204")
        self.assertEqual(meta["summary"]["available_beds"], 15)
        self.assertEqual(meta["status_counts"]["available"], 7)
        meta_empty, rows_empty = board(hostel_id=self.mh.pk, floor=2, status="available", q="999")
        self.assertEqual(rows_empty, [])
        self.assertEqual(meta_empty["summary"]["available_beds"], 15)

    def test_directory_queries(self):
        eligible = students(is_active=True, assigned=False)
        self.assertEqual(eligible.count(), 5)
        self.assertEqual(students(is_active=True).count(), 46)
        self.assertEqual(stays().count(), 41)
        self.assertEqual(stays(status="all", student_id=self.kavya.pk).count(), 0)

    def test_flow_contract(self):
        steps = FIXTURE["flow"]["steps"]
        floor = lambda: summarize(room_balances().filter(hostel_id=self.mh.pk, floor=2))
        campus = lambda: summarize(room_balances())["summary"]
        needing = lambda: students(is_active=True, assigned=False).count()

        def room_occupied(room_id):
            return balance(room_balances().get(pk=room_id))["occupied"]

        before = steps[0]
        self.assertEqual(room_occupied(self.room204.pk), before["source_occupied"])
        self.assertEqual(room_occupied(self.room208.pk), before["destination_occupied"])
        self.assertEqual(floor()["summary"]["occupancy_percent"], before["floor_percent"])
        self.assertEqual(campus()["available_beds"], before["campus_free"])
        self.assertEqual(needing(), before["needing_rooms"])

        saved = assign(student_id=self.kavya.pk, room_id=self.room204.pk, actor=self.actor)
        after = steps[1]
        self.assertEqual(room_occupied(self.room204.pk), after["source_occupied"])
        self.assertEqual(floor()["summary"]["occupancy_percent"], after["floor_percent"])
        self.assertEqual(campus()["available_beds"], after["campus_free"])
        self.assertEqual(needing(), after["needing_rooms"])
        self.assertEqual(saved["rooms"][0]["status"], "full")

        moved = transfer(
            allocation_id=saved["allocation"]["id"],
            room_id=self.room208.pk,
            actor=self.actor,
        )
        after = steps[2]
        self.assertEqual(room_occupied(self.room204.pk), after["source_occupied"])
        self.assertEqual(room_occupied(self.room208.pk), after["destination_occupied"])
        self.assertEqual(floor()["summary"]["occupancy_percent"], after["floor_percent"])
        self.assertEqual(moved["rooms"][0]["id"], self.room204.pk)
        self.assertEqual(moved["rooms"][1]["id"], self.room208.pk)
        self.assertEqual(moved["previous"]["end_reason"], "transfer")

        ended = check_out(allocation_id=moved["allocation"]["id"], actor=self.actor)
        after = steps[3]
        self.assertEqual(room_occupied(self.room204.pk), after["source_occupied"])
        self.assertEqual(room_occupied(self.room208.pk), after["destination_occupied"])
        self.assertEqual(floor()["summary"]["occupancy_percent"], after["floor_percent"])
        self.assertEqual(campus()["available_beds"], after["campus_free"])
        self.assertEqual(needing(), after["needing_rooms"])
        self.assertEqual(ended["allocation"]["end_reason"], "checkout")
        self.assertEqual(Allocation.objects.filter(student=self.kavya).count(), 2)
