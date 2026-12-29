from housing.models import Student
from housing.tests.factory import csrf_json, load_fixture, make_admin, make_warden, signed_in_client
from django.test import TestCase


class StudentTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client, self.token = signed_in_client(self.admin)

    def test_create_update_delete_and_permissions(self):
        created = csrf_json(
            self.client, "post", "/api/students/",
            {"student_no": " st-26-099 ", "full_name": "  Nimal Silva "}, self.token,
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["student_no"], "ST-26-099")
        self.assertEqual(created.json()["full_name"], "Nimal Silva")
        self.assertTrue(created.json()["is_active"])
        self.assertIsNone(created.json()["current_allocation"])
        student_id = created.json()["id"]

        duplicate = csrf_json(
            self.client, "post", "/api/students/",
            {"student_no": "ST-26-099", "full_name": "Another"}, self.token,
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["code"], "duplicate_code")

        unexpected = csrf_json(
            self.client, "post", "/api/students/",
            {"student_no": "ST-26-100", "full_name": "Other", "room_id": 1}, self.token,
        )
        self.assertEqual(unexpected.status_code, 400)
        self.assertEqual(unexpected.json()["code"], "validation_error")
        self.assertIn("room_id", unexpected.json()["fields"])

        patched = csrf_json(
            self.client, "patch", f"/api/students/{student_id}/",
            {"full_name": "Nimal Jayasuriya"}, self.token,
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["full_name"], "Nimal Jayasuriya")

        warden_client, warden_token = signed_in_client(make_warden())
        warden_create = csrf_json(
            warden_client, "post", "/api/students/",
            {"student_no": "ST-26-101", "full_name": "Warden Student"}, warden_token,
        )
        self.assertEqual(warden_create.status_code, 201)
        warden_delete = csrf_json(
            warden_client, "delete", f"/api/students/{student_id}/", {}, warden_token,
        )
        self.assertEqual(warden_delete.status_code, 403)

        deleted = csrf_json(self.client, "delete", f"/api/students/{student_id}/",
                            {}, self.token)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Student.objects.filter(pk=student_id).exists())

    def test_housed_student_guards(self):
        fixture = load_fixture(actor=self.admin)
        housed = fixture["students"]["ST-26-011"]
        kavya = fixture["students"]["ST-26-042"]

        deactivate = csrf_json(
            self.client, "patch", f"/api/students/{housed.pk}/",
            {"is_active": False}, self.token,
        )
        self.assertEqual(deactivate.status_code, 409)
        self.assertEqual(deactivate.json()["code"], "student_housed")

        rename = csrf_json(
            self.client, "patch", f"/api/students/{housed.pk}/",
            {"student_no": "ST-26-999"}, self.token,
        )
        self.assertEqual(rename.status_code, 409)
        self.assertEqual(rename.json()["code"], "identifier_in_use")

        delete_housed = csrf_json(self.client, "delete", f"/api/students/{housed.pk}/",
                                  {}, self.token)
        self.assertEqual(delete_housed.status_code, 409)
        self.assertEqual(delete_housed.json()["code"], "record_in_use")

        deactivate_unassigned = csrf_json(
            self.client, "patch", f"/api/students/{kavya.pk}/",
            {"is_active": False}, self.token,
        )
        self.assertEqual(deactivate_unassigned.status_code, 200)
        self.assertFalse(deactivate_unassigned.json()["is_active"])

        reactivated = csrf_json(
            self.client, "patch", f"/api/students/{kavya.pk}/",
            {"is_active": True}, self.token,
        )
        self.assertEqual(reactivated.status_code, 200)
        self.assertTrue(reactivated.json()["is_active"])
