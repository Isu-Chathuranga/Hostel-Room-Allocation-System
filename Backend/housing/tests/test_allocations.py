from housing.models import Allocation
from housing.tests.factory import FIXTURE, csrf_json, load_fixture, make_admin, make_warden, signed_in_client
from django.test import TestCase


class AllocationFlowTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client, self.token = signed_in_client(self.admin)
        self.fixture = load_fixture(actor=self.admin)
        self.flow = FIXTURE["flow"]
        self.source = self.fixture["rooms"][(self.flow["source_room"]["hostel_code"], self.flow["source_room"]["number"])]
        self.destination = self.fixture["rooms"][(self.flow["destination_room"]["hostel_code"], self.flow["destination_room"]["number"])]
        self.kavya = self.fixture["students"][self.flow["student_no"]]
        self.mahaweli = self.fixture["hostels"]["MH"]

    def assert_step(self, expected):
        source = self.client.get(f"/api/rooms/{self.source.pk}/").json()
        destination = self.client.get(f"/api/rooms/{self.destination.pk}/").json()
        floor = self.client.get(f"/api/rooms/?hostel_id={self.mahaweli.pk}&floor=2").json()
        overview = self.client.get("/api/overview/").json()
        summary = floor["summary"]
        counts = floor["status_counts"]
        self.assertEqual(source["occupied"], expected["source_occupied"])
        self.assertEqual(destination["occupied"], expected["destination_occupied"])
        self.assertEqual(summary["occupied_beds"], expected["floor_occupied"])
        self.assertEqual(summary["usable_beds"], expected["floor_usable"])
        self.assertEqual(summary["available_beds"], expected["floor_free"])
        self.assertEqual(summary["occupancy_percent"], expected["floor_percent"])
        self.assertEqual(counts["available"], expected["available_rooms"])
        self.assertEqual(counts["full"], expected["full_rooms"])
        self.assertEqual(counts["maintenance"], expected["maintenance_rooms"])
        self.assertEqual(overview["summary"]["available_beds"], expected["campus_free"])
        self.assertEqual(overview["unassigned_count"], expected["needing_rooms"])

    def test_fixture_flow_contract(self):
        steps = {step["event"]: step for step in self.flow["steps"]}
        self.assert_step(steps["before"])

        assigned = csrf_json(
            self.client, "post", "/api/allocations/",
            {"student_id": self.kavya.pk, "room_id": self.source.pk}, self.token,
        )
        self.assertEqual(assigned.status_code, 201)
        payload = assigned.json()
        allocation_id = payload["allocation"]["id"]
        self.assertEqual(payload["allocation"]["student_no"], self.kavya.student_no)
        self.assertEqual(payload["allocation"]["student_name"], self.kavya.full_name)
        self.assertEqual(payload["allocation"]["room_number"], self.source.number)
        self.assertEqual(payload["allocation"]["status"], "active")
        self.assertEqual(payload["allocation"]["assigned_by"], self.admin.pk)
        self.assertIsNone(payload["allocation"]["ended_at"])
        self.assertEqual(payload["rooms"][0]["occupied"], 4)
        self.assertEqual(payload["room"]["occupied"], 4)
        self.assert_step(steps["assign"])

        moved = csrf_json(
            self.client, "post", f"/api/allocations/{allocation_id}/transfer/",
            {"room_id": self.destination.pk}, self.token,
        )
        self.assertEqual(moved.status_code, 200)
        moved_data = moved.json()
        self.assertEqual(moved_data["previous"]["id"], allocation_id)
        self.assertEqual(moved_data["previous"]["end_reason"], "transfer")
        self.assertEqual(moved_data["previous"]["ended_by"], self.admin.pk)
        self.assertEqual(moved_data["previous"]["status"], "ended")
        self.assertEqual(moved_data["allocation"]["room_number"], self.destination.number)
        self.assertEqual(moved_data["rooms"][0]["id"], self.source.pk)
        self.assertEqual(moved_data["rooms"][1]["id"], self.destination.pk)
        self.assertNotEqual(moved_data["allocation"]["id"], allocation_id)
        self.assert_step(steps["transfer"])

        new_allocation_id = moved_data["allocation"]["id"]
        checked_out = csrf_json(
            self.client, "post", f"/api/allocations/{new_allocation_id}/checkout/",
            {}, self.token,
        )
        self.assertEqual(checked_out.status_code, 200)
        closed = checked_out.json()
        self.assertEqual(closed["allocation"]["end_reason"], "checkout")
        self.assertEqual(closed["allocation"]["ended_by"], self.admin.pk)
        self.assertEqual(closed["allocation"]["status"], "ended")
        self.assertEqual(closed["rooms"][0]["occupied"], 0)
        self.assert_step(steps["check_out"])
        self.assertEqual(Allocation.objects.filter(student=self.kavya, ended_at__isnull=True).count(), 0)

    def test_allocation_errors(self):
        occupied = self.client.get(f"/api/rooms/{self.source.pk}/").json()
        active_id = occupied["residents_page"]["results"][0]["allocation_id"]

        housed_student = self.fixture["students"]["ST-26-011"]
        already = csrf_json(
            self.client, "post", "/api/allocations/",
            {"student_id": housed_student.pk, "room_id": self.destination.pk}, self.token,
        )
        self.assertEqual(already.status_code, 409)
        self.assertEqual(already.json()["code"], "student_already_allocated")

        csrf_json(
            self.client, "patch", f"/api/students/{self.kavya.pk}/",
            {"is_active": False}, self.token,
        )
        inactive = csrf_json(
            self.client, "post", "/api/allocations/",
            {"student_id": self.kavya.pk, "room_id": self.destination.pk}, self.token,
        )
        self.assertEqual(inactive.status_code, 409)
        self.assertEqual(inactive.json()["code"], "student_inactive")
        csrf_json(
            self.client, "patch", f"/api/students/{self.kavya.pk}/",
            {"is_active": True}, self.token,
        )

        closed_room = self.fixture["rooms"][("MH", "211")]
        closed = csrf_json(
            self.client, "post", "/api/allocations/",
            {"student_id": self.kavya.pk, "room_id": closed_room.pk}, self.token,
        )
        self.assertEqual(closed.status_code, 409)
        self.assertEqual(closed.json()["code"], "room_closed")

        full_room = self.fixture["rooms"][("MH", "201")]
        full = csrf_json(
            self.client, "post", "/api/allocations/",
            {"student_id": self.kavya.pk, "room_id": full_room.pk}, self.token,
        )
        self.assertEqual(full.status_code, 409)
        self.assertEqual(full.json()["code"], "room_full")

        same = csrf_json(
            self.client, "post", f"/api/allocations/{active_id}/transfer/",
            {"room_id": self.source.pk}, self.token,
        )
        self.assertEqual(same.status_code, 400)
        self.assertEqual(same.json()["code"], "same_room")

        transfer_full = csrf_json(
            self.client, "post", f"/api/allocations/{active_id}/transfer/",
            {"room_id": full_room.pk}, self.token,
        )
        self.assertEqual(transfer_full.status_code, 409)
        self.assertEqual(transfer_full.json()["code"], "room_full")

        transfer_closed = csrf_json(
            self.client, "post", f"/api/allocations/{active_id}/transfer/",
            {"room_id": closed_room.pk}, self.token,
        )
        self.assertEqual(transfer_closed.status_code, 409)
        self.assertEqual(transfer_closed.json()["code"], "room_closed")

        self.assertEqual(Allocation.objects.filter(pk=active_id, ended_at__isnull=True).count(), 1)
        checked_out = csrf_json(
            self.client, "post", f"/api/allocations/{active_id}/checkout/",
            {}, self.token,
        )
        self.assertEqual(checked_out.status_code, 200)
        again = csrf_json(
            self.client, "post", f"/api/allocations/{active_id}/checkout/",
            {}, self.token,
        )
        self.assertEqual(again.status_code, 409)
        self.assertEqual(again.json()["code"], "allocation_ended")

        missing = csrf_json(
            self.client, "post", "/api/allocations/999999/checkout/", {}, self.token,
        )
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["code"], "not_found")

        bad_body = csrf_json(
            self.client, "post", "/api/allocations/",
            {"student_id": self.kavya.pk, "room_id": True}, self.token,
        )
        self.assertEqual(bad_body.status_code, 400)
        self.assertEqual(bad_body.json()["code"], "validation_error")

    def test_warden_can_manage_allocations(self):
        warden_client, warden_token = signed_in_client(make_warden())
        assigned = csrf_json(
            warden_client, "post", "/api/allocations/",
            {"student_id": self.kavya.pk, "room_id": self.source.pk}, warden_token,
        )
        self.assertEqual(assigned.status_code, 201)
        allocation_id = assigned.json()["allocation"]["id"]
        moved = csrf_json(
            warden_client, "post", f"/api/allocations/{allocation_id}/transfer/",
            {"room_id": self.destination.pk}, warden_token,
        )
        self.assertEqual(moved.status_code, 200)
        closed = csrf_json(
            warden_client, "post", f"/api/allocations/{moved.json()['allocation']['id']}/checkout/",
            {}, warden_token,
        )
        self.assertEqual(closed.status_code, 200)
