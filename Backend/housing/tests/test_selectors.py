from django.test import TestCase

from housing.models import Hostel, Room
from housing.selectors.availability import hostel_balance, room_balances
from housing.selectors.directory import students
from housing.selectors.overview import overview
from housing.tests.factory import load_fixture, make_admin


class SelectorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = make_admin()
        cls.data = load_fixture(actor=cls.actor, include_history=True)

    def test_overview_shape_and_totals(self):
        result = overview()
        self.assertEqual(result["student_count"], 46)
        self.assertEqual(result["unassigned_count"], 5)
        self.assertEqual(result["summary"]["occupancy_percent"], 68)
        self.assertEqual(result["summary"]["occupied_beds"], 41)
        self.assertEqual(result["summary"]["available_beds"], 19)
        self.assertEqual(result["summary"]["hostel_count"], 2)
        self.assertEqual(result["summary"]["active_students"], 46)
        self.assertEqual(result["summary"]["needs_room"], 5)
        self.assertEqual(len(result["hostels"]), 2)
        self.assertEqual(len(result["recent_allocations"]), 3)
        self.assertEqual(result["hostels"][0]["code"], "KH")
        self.assertEqual(result["hostels"][1]["unavailable_rooms"], 1)
        self.assertEqual(result["hostels"][1]["usable_capacity"], 44)
        self.assertEqual(result["hostels"][1]["free_spaces"], 15)
        self.assertEqual(result["hostels"][1]["status_counts"]["maintenance"], 1)

    def test_hostel_balance_includes_empty_hostel(self):
        empty = Hostel.objects.create(code="EW", name="East Wing")
        row = hostel_balance(empty, list(room_balances().filter(hostel_id=empty.pk)))
        self.assertEqual(row["floors"], [])
        self.assertEqual(row["summary"]["occupancy_percent"], None)
        self.assertEqual(row["summary"]["room_count"], 0)

    def test_history_is_visible(self):
        kavya = self.data["students"]["ST-26-042"]
        saved = students(is_active=True, assigned=False)
        self.assertIn(kavya, list(saved))
        actor_stays = kavya.allocations.order_by("started_at")
        self.assertEqual([a.end_reason for a in actor_stays], ["transfer", "checkout"])
