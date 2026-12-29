from housing.models import Hostel, Room
from housing.tests.factory import csrf_json, load_fixture, make_admin, make_warden, signed_in_client
from django.test import TestCase


class InventoryTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client, self.token = signed_in_client(self.admin)

    def test_hostel_create_update_delete_and_duplicates(self):
        created = csrf_json(
            self.client, "post", "/api/hostels/",
            {"code": "mh", "name": "  Mahaweli Hall  "}, self.token,
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["code"], "MH")
        self.assertEqual(created.json()["name"], "Mahaweli Hall")
        self.assertEqual(created.json()["summary"]["room_count"], 0)
        hostel_id = created.json()["id"]

        duplicate = csrf_json(
            self.client, "post", "/api/hostels/",
            {"code": "MH", "name": "Other Hall"}, self.token,
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["code"], "duplicate_code")

        patched = csrf_json(
            self.client, "patch", f"/api/hostels/{hostel_id}/",
            {"name": "Mahaweli East"}, self.token,
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["name"], "Mahaweli East")

        warden_client, warden_token = signed_in_client(make_warden())
        forbidden = csrf_json(
            warden_client, "post", "/api/hostels/",
            {"code": "WH", "name": "Warden Hall"}, warden_token,
        )
        self.assertEqual(forbidden.status_code, 403)

        empty = csrf_json(self.client, "post", "/api/hostels/",
                          {"code": "WH", "name": "Warden Hall"}, self.token)
        self.assertEqual(empty.status_code, 201)
        deleted = csrf_json(self.client, "delete", f"/api/hostels/{empty.json()['id']}/",
                            {}, self.token)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Hostel.objects.filter(code="WH").exists())

    def test_hostel_with_rooms_cannot_be_deleted_or_renamed_with_history(self):
        fixture = load_fixture(actor=self.admin)
        hostel = fixture["hostels"]["MH"]
        room = fixture["rooms"][("MH", "204")]

        blocked = csrf_json(self.client, "delete", f"/api/hostels/{hostel.pk}/", {}, self.token)
        self.assertEqual(blocked.status_code, 409)
        self.assertEqual(blocked.json()["code"], "record_in_use")

        renamed = csrf_json(self.client, "patch", f"/api/hostels/{hostel.pk}/",
                            {"code": "MC"}, self.token)
        self.assertEqual(renamed.status_code, 409)
        self.assertEqual(renamed.json()["code"], "identifier_in_use")
        self.assertEqual(room.allocations.count(), 3)

    def test_room_create_update_close_reopen_and_delete(self):
        fixture = load_fixture(actor=self.admin)
        mh = fixture["hostels"]["MH"]
        kh = fixture["hostels"]["KH"]
        room204 = fixture["rooms"][("MH", "204")]

        created = csrf_json(
            self.client, "post", "/api/rooms/",
            {"hostel_id": kh.pk, "number": "204", "floor": 1, "capacity": 3},
            self.token,
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["status"], "available")
        self.assertEqual(created.json()["available"], 3)
        new_room_id = created.json()["id"]

        duplicate = csrf_json(
            self.client, "post", "/api/rooms/",
            {"hostel_id": mh.pk, "number": "204", "floor": 2, "capacity": 4},
            self.token,
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["code"], "duplicate_room")

        bad_capacity = csrf_json(
            self.client, "patch", f"/api/rooms/{new_room_id}/",
            {"capacity": 0}, self.token,
        )
        self.assertEqual(bad_capacity.status_code, 400)
        self.assertEqual(bad_capacity.json()["code"], "validation_error")

        bad_floor = csrf_json(
            self.client, "post", "/api/rooms/",
            {"hostel_id": kh.pk, "number": "105", "floor": -1, "capacity": 2},
            self.token,
        )
        self.assertEqual(bad_floor.status_code, 400)

        closed = csrf_json(
            self.client, "patch", f"/api/rooms/{new_room_id}/",
            {"is_open": False}, self.token,
        )
        self.assertEqual(closed.status_code, 200)
        self.assertEqual(closed.json()["status"], "maintenance")
        self.assertEqual(closed.json()["available"], 0)

        reopened = csrf_json(
            self.client, "patch", f"/api/rooms/{new_room_id}/",
            {"is_open": True, "capacity": 2}, self.token,
        )
        self.assertEqual(reopened.status_code, 200)
        self.assertEqual(reopened.json()["status"], "available")
        self.assertEqual(reopened.json()["capacity"], 2)

        deleted = csrf_json(self.client, "delete", f"/api/rooms/{new_room_id}/", {}, self.token)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Room.objects.filter(pk=new_room_id).exists())

    def test_occupied_room_guards(self):
        fixture = load_fixture(actor=self.admin)
        occupied = fixture["rooms"][("MH", "204")]
        empty = fixture["rooms"][("MH", "208")]

        below = csrf_json(self.client, "patch", f"/api/rooms/{occupied.pk}/",
                          {"capacity": 2}, self.token)
        self.assertEqual(below.status_code, 409)
        self.assertEqual(below.json()["code"], "capacity_below_occupancy")

        close_occupied = csrf_json(self.client, "patch", f"/api/rooms/{occupied.pk}/",
                                   {"is_open": False}, self.token)
        self.assertEqual(close_occupied.status_code, 409)
        self.assertEqual(close_occupied.json()["code"], "room_occupied")

        rename_history = csrf_json(self.client, "patch", f"/api/rooms/{occupied.pk}/",
                                   {"number": "299"}, self.token)
        self.assertEqual(rename_history.status_code, 409)
        self.assertEqual(rename_history.json()["code"], "identifier_in_use")

        move_history = csrf_json(self.client, "patch", f"/api/rooms/{occupied.pk}/",
                                 {"hostel_id": fixture["hostels"]["KH"].pk}, self.token)
        self.assertEqual(move_history.status_code, 409)
        self.assertEqual(move_history.json()["code"], "identifier_in_use")

        delete_used = csrf_json(self.client, "delete", f"/api/rooms/{occupied.pk}/",
                                {}, self.token)
        self.assertEqual(delete_used.status_code, 409)
        self.assertEqual(delete_used.json()["code"], "record_in_use")

        delete_empty = csrf_json(self.client, "delete", f"/api/rooms/{empty.pk}/",
                                 {}, self.token)
        self.assertEqual(delete_empty.status_code, 204)
        self.assertFalse(Room.objects.filter(pk=empty.pk).exists())
