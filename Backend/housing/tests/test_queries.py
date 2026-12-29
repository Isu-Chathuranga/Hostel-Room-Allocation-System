from housing.tests.factory import load_fixture, make_admin, signed_in_client
from django.test import TestCase


class QueryTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client, self.token = signed_in_client(self.admin)
        self.fixture = load_fixture(actor=self.admin)
        self.mh = self.fixture["hostels"]["MH"]
        self.kh = self.fixture["hostels"]["KH"]

    def test_strict_validation_and_pagination(self):
        cases = [
            ("/api/rooms/?unexpected=1", "unexpected"),
            ("/api/rooms/?floor=-1", "floor"),
            ("/api/rooms/?status=unknown", "status"),
            ("/api/rooms/?page=0", "page"),
            ("/api/rooms/?page_size=101", "page_size"),
            ("/api/students/?is_active=maybe", "is_active"),
            ("/api/students/?assigned=yes", "assigned"),
            ("/api/allocations/?status=unknown", "status"),
            ("/api/hostels/?page=0", "page"),
            (f"/api/rooms/{self.fixture['rooms'][('MH', '204')].pk}/?residents_page=0", "residents_page"),
            (f"/api/rooms/{self.fixture['rooms'][('MH', '204')].pk}/?page=2", "page"),
        ]
        for path, field in cases:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 400, path)
            self.assertEqual(response.json()["code"], "validation_error", path)
            self.assertIn(field, response.json()["fields"], path)

        overflow = self.client.get("/api/rooms/?page=99&page_size=20")
        self.assertEqual(overflow.status_code, 404)
        second = self.client.get("/api/rooms/?page=2&page_size=10").json()
        self.assertEqual(len(second["results"]), 6)
        self.assertEqual(second["count"], 16)
        self.assertEqual(second["summary"]["occupancy_percent"], 68)

    def test_room_list_filters_and_resident_pages(self):
        floor = self.client.get(f"/api/rooms/?hostel_id={self.mh.pk}&floor=2").json()
        self.assertEqual(floor["count"], 12)
        self.assertEqual(floor["summary"]["occupied_beds"], 29)
        self.assertEqual(floor["summary"]["usable_beds"], 44)
        self.assertEqual(floor["summary"]["available_beds"], 15)
        self.assertEqual(floor["summary"]["occupancy_percent"], 66)
        self.assertEqual(floor["status_counts"], {"available": 7, "full": 4, "maintenance": 1, "all": 12})

        full = self.client.get("/api/rooms/?status=full").json()
        self.assertEqual(full["count"], 6)
        self.assertTrue(all(row["status"] == "full" for row in full["results"]))

        maintenance = self.client.get("/api/rooms/?status=maintenance").json()
        self.assertEqual(maintenance["count"], 1)
        self.assertEqual(maintenance["results"][0]["number"], "211")

        search = self.client.get("/api/rooms/?q=201").json()
        self.assertEqual(search["count"], 1)
        self.assertEqual(search["results"][0]["hostel_name"], "Mahaweli Hall")

        room204 = self.fixture["rooms"][("MH", "204")]
        first = self.client.get(f"/api/rooms/{room204.pk}/?residents_page=1").json()
        self.assertEqual(first["occupied"], 3)
        self.assertEqual(first["residents_page"]["count"], 3)
        self.assertEqual(len(first["residents"]), 3)
        self.assertEqual([row["student_no"] for row in first["residents"]], [
            "ST-26-011", "ST-26-012", "ST-26-013",
        ])
        second = self.client.get(f"/api/rooms/{room204.pk}/?residents_page=2")
        self.assertEqual(second.status_code, 404)
        self.assertEqual(self.client.get(f"/api/rooms/{room204.pk}/?residents_page=1").json()["residents_page"]["count"], 3)

    def test_student_hostel_and_allocation_filters(self):
        unassigned = self.client.get("/api/students/?assigned=false").json()
        self.assertEqual(unassigned["count"], 5)
        self.assertEqual(unassigned["results"][0]["student_no"], "ST-26-042")
        assigned = self.client.get("/api/students/?assigned=true").json()
        self.assertEqual(assigned["count"], 41)
        self.assertIsNotNone(assigned["results"][0]["current_allocation"])

        search = self.client.get("/api/students/?q=Kavya").json()
        self.assertEqual(search["count"], 1)
        self.assertEqual(search["results"][0]["full_name"], "Kavya Jayasinghe")

        hostels = self.client.get("/api/hostels/?q=Kelani").json()
        self.assertEqual(hostels["count"], 1)
        self.assertEqual(hostels["results"][0]["code"], "KH")

        active = self.client.get("/api/allocations/").json()
        self.assertEqual(active["count"], 41)
        self.assertTrue(all(row["status"] == "active" for row in active["results"]))
        ended = self.client.get("/api/allocations/?status=ended").json()
        self.assertEqual(ended["count"], 0)
        by_hostel = self.client.get(f"/api/allocations/?hostel_id={self.kh.pk}").json()
        self.assertEqual(by_hostel["count"], 12)
        by_room = self.client.get(f"/api/allocations/?room_id={self.fixture['rooms'][('MH', '204')].pk}").json()
        self.assertEqual(by_room["count"], 3)
        by_student = self.client.get(
            f"/api/allocations/?student_id={self.fixture['students']['ST-26-011'].pk}"
        ).json()
        self.assertEqual(by_student["count"], 1)
        by_name = self.client.get("/api/allocations/?q=Kavya").json()
        self.assertEqual(by_name["count"], 0)

    def test_unsupported_methods_and_missing_records(self):
        self.assertEqual(self.client.put(
            "/api/hostels/1/", data="{}",
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.token,
        ).status_code, 405)
        self.assertEqual(self.client.get("/api/hostels/9999/").status_code, 404)
        self.assertEqual(self.client.get("/api/rooms/9999/").status_code, 404)
        self.assertEqual(self.client.get("/api/students/9999/").status_code, 404)
        self.assertEqual(self.client.get("/api/allocations/9999/").status_code, 404)
        self.assertEqual(self.client.get("/api/hostels/not-a-number/").status_code, 404)

    def test_csrf_enforced_on_json_writes(self):
        client = self.client
        body = '{"code": "ZZ", "name": "No Token"}'
        response = client.post("/api/hostels/", data=body, content_type="application/json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")
