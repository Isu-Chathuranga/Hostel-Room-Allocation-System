import json

from django.contrib import admin
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import Client, RequestFactory, TestCase
from rest_framework.exceptions import PermissionDenied

from housing.admin import ReadOnlyHousingAdmin
from housing.models import Hostel
from housing.permissions import ADMIN_GROUP, WARDEN_GROUP, access_for, allows, require_permission
from housing.serializers.session import LoginInput
from housing.tests.factory import (
    csrf_json,
    make_admin,
    make_unassigned,
    make_user,
    make_warden,
    signed_in_client,
)


class AuthTests(TestCase):
    def test_csrf_login_rotation_logout_and_me(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get("/api/health/").json(), {"status": "ok"})

        csrf = client.get("/api/auth/csrf/")
        self.assertEqual(csrf.status_code, 200)
        first_token = csrf.json()["csrfToken"]
        self.assertTrue(first_token)

        body = json.dumps({"username": "warden_user", "password": "pass12345"})
        no_token = client.post(
            "/api/auth/login/", data=body, content_type="application/json"
        )
        self.assertEqual(no_token.status_code, 403)
        self.assertEqual(no_token.json()["code"], "csrf_failed")

        bad = client.post(
            "/api/auth/login/", data=body, content_type="application/json",
            HTTP_X_CSRFTOKEN=first_token,
        )
        self.assertEqual(bad.status_code, 401)
        self.assertEqual(bad.json()["code"], "invalid_credentials")

        make_warden()
        signed = client.post(
            "/api/auth/login/", data=body, content_type="application/json",
            HTTP_X_CSRFTOKEN=first_token,
        )
        self.assertEqual(signed.status_code, 200)
        payload = signed.json()
        self.assertEqual(payload["role"], "Warden")
        self.assertEqual(payload["permissions"], ["housing.read", "students.write", "allocations.write"])
        self.assertNotIn("password", payload)
        rotated = payload["csrfToken"]
        self.assertNotEqual(rotated, first_token)

        stale_write = csrf_json(client, "post", "/api/students/",
                                {"student_no": "ST-1", "full_name": "A B"}, first_token)
        self.assertEqual(stale_write.status_code, 403)
        self.assertEqual(stale_write.json()["code"], "csrf_failed")

        self.assertEqual(client.get("/api/auth/me/").json()["role"], "Warden")
        self.assertEqual(
            csrf_json(client, "post", "/api/students/",
                      {"student_no": "ST-1", "full_name": "A B"}, rotated).status_code,
            201,
        )
        logout = client.post(
            "/api/auth/logout/", data="{}", content_type="application/json",
            HTTP_X_CSRFTOKEN=rotated,
        )
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(logout.json(), {})
        me = client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 401)
        self.assertEqual(me.json()["code"], "unauthenticated")

    def test_login_rotates_token(self):
        self.test_csrf_login_rotation_logout_and_me()

    def test_roles_and_permissions(self):
        admin = make_admin("admin_user")
        warden = make_warden("warden_user")
        none = make_unassigned("no_role")
        conflicting = make_user("both_groups")
        conflicting.groups.add(
            Group.objects.get_or_create(name=ADMIN_GROUP)[0],
            Group.objects.get_or_create(name=WARDEN_GROUP)[0],
        )
        inactive = make_warden("inactive_warden")
        inactive.is_active = False
        inactive.save()

        for user in (none, conflicting, inactive):
            client = Client(enforce_csrf_checks=True)
            token = client.get("/api/auth/csrf/").json()["csrfToken"]
            res = client.post(
                "/api/auth/login/",
                data=json.dumps({"username": user.username, "password": "pass12345"}),
                content_type="application/json",
                HTTP_X_CSRFTOKEN=token,
            )
            if user == inactive:
                self.assertEqual(res.status_code, 401)
                continue
            self.assertEqual(res.status_code, 200)
            token = res.json()["csrfToken"]
            self.assertIsNone(res.json()["role"])
            self.assertEqual(res.json()["permissions"], [])
            self.assertEqual(client.get("/api/overview/").status_code, 403)
            self.assertEqual(
                csrf_json(client, "post", "/api/students/",
                          {"student_no": "ST-9", "full_name": "No Role"}, token).status_code,
                403,
            )

        admin_client, admin_token = signed_in_client(admin)
        self.assertEqual(
            csrf_json(admin_client, "post", "/api/hostels/",
                      {"code": "AH", "name": "Admin Hall"}, admin_token).status_code,
            201,
        )
        warden_client, warden_token = signed_in_client(warden)
        self.assertEqual(
            csrf_json(warden_client, "post", "/api/hostels/",
                      {"code": "WH", "name": "Warden Hall"}, warden_token).status_code,
            403,
        )
        self.assertEqual(Hostel.objects.count(), 1)

    def test_role_matrix(self):
        self.test_roles_and_permissions()

    def test_login_input_and_admin(self):
        warden = make_warden()
        factory = RequestFactory()
        request = factory.get("/admin/")
        request.user = warden
        model_admin = admin.site._registry[Hostel]
        self.assertIsInstance(model_admin, ReadOnlyHousingAdmin)
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_change_permission(request))
        self.assertFalse(model_admin.has_delete_permission(request))
        self.assertTrue(model_admin.has_view_permission(request))
        self.assertIsNone(model_admin.actions)
        self.assertEqual(model_admin.get_readonly_fields(request), [f.name for f in Hostel._meta.fields])

        incomplete = LoginInput(data={"username": "warden_user"})
        self.assertFalse(incomplete.is_valid())
        self.assertIn("password", incomplete.errors)

        unexpected = LoginInput(data={"username": "warden_user", "password": "pass12345", "role": "Administrator"})
        self.assertFalse(unexpected.is_valid())
        self.assertIn("role", unexpected.errors)

        valid = LoginInput(data={"username": "warden_user", "password": " pass 12345 "})
        self.assertTrue(valid.is_valid(), valid.errors)
        self.assertEqual(valid.validated_data["password"], " pass 12345 ")
        self.assertNotIn("password", valid.data)

        self.assertTrue(allows(warden, "allocations.write"))
        self.assertFalse(allows(warden, "inventory.write"))
        self.assertFalse(allows(warden, "unmapped.action"))
        with self.assertRaises(PermissionDenied):
            require_permission(warden, "inventory.write")
        require_permission(warden, "housing.read")
        self.assertEqual(access_for(warden)["role"], "Warden")

    def test_login_throttle(self):
        cache.clear()
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/auth/csrf/").json()["csrfToken"]
        for _ in range(5):
            res = client.post(
                "/api/auth/login/",
                data=json.dumps({"username": "ghost", "password": "wrong"}),
                content_type="application/json",
                HTTP_X_CSRFTOKEN=token,
            )
            self.assertEqual(res.status_code, 401)
        locked = client.post(
            "/api/auth/login/",
            data=json.dumps({"username": "ghost", "password": "wrong"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(locked.status_code, 429)
        self.assertIn("Retry-After", locked)
        cache.clear()
