import json
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client
from django.utils import timezone

from housing.models import Allocation, Hostel, Room, Student
from housing.permissions import ADMIN_GROUP, WARDEN_GROUP

FIXTURE_PATH = Path(settings.BASE_DIR).parent / "contracts" / "flow.json"
FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def make_user(username, *, role=None, is_staff=False, is_superuser=False, password="pass12345"):
    user = get_user_model().objects.create_user(
        username=username, password=password, is_staff=is_staff, is_superuser=is_superuser
    )
    user.first_name = "N."
    user.last_name = "Perera"
    user.save()
    if role is not None:
        user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


def make_admin(username="admin_user"):
    return make_user(username, role=ADMIN_GROUP, is_staff=True)


def make_warden(username="warden_user"):
    return make_user(username, role=WARDEN_GROUP)


def make_unassigned(username="staff_no_role"):
    return make_user(username, is_staff=True)


def load_fixture(*, actor, include_history=False):
    demo = FIXTURE["demo"]
    hostels = {}
    for entry in demo["hostels"]:
        hostels[entry["code"]] = Hostel.objects.create(code=entry["code"], name=entry["name"])
    rooms = {}
    for entry in demo["rooms"]:
        rooms[(entry["hostel_code"], entry["number"])] = Room.objects.create(
            hostel=hostels[entry["hostel_code"]],
            number=entry["number"],
            floor=entry["floor"],
            capacity=entry["capacity"],
            is_open=entry["is_open"],
        )
    students = {}
    for entry in demo["students"]:
        students[entry["student_no"]] = Student.objects.create(
            student_no=entry["student_no"],
            full_name=entry["full_name"],
            is_active=True,
        )
    base = timezone.now() - timedelta(days=30)
    for entry in demo["rooms"]:
        room = rooms[(entry["hostel_code"], entry["number"])]
        for index, student_no in enumerate(entry["occupants"]):
            Allocation.objects.create(
                student=students[student_no],
                room=room,
                started_at=base + timedelta(minutes=index),
                assigned_by=actor,
            )
    if include_history:
        from housing.services.allocations import assign, check_out, transfer

        flow = FIXTURE["flow"]
        source = rooms[(flow["source_room"]["hostel_code"], flow["source_room"]["number"])]
        destination = rooms[(flow["destination_room"]["hostel_code"], flow["destination_room"]["number"])]
        kavya = students[flow["student_no"]]
        saved = assign(student_id=kavya.pk, room_id=source.pk, actor=actor)
        moved = transfer(allocation_id=saved["allocation"]["id"], room_id=destination.pk, actor=actor)
        check_out(allocation_id=moved["allocation"]["id"], actor=actor)
    return {"hostels": hostels, "rooms": rooms, "students": students}


def signed_in_client(user):
    client = Client(enforce_csrf_checks=True)
    token = client.get("/api/auth/csrf/").json()["csrfToken"]
    response = client.post(
        "/api/auth/login/",
        data=json.dumps({"username": user.username, "password": "pass12345"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
    )
    if response.status_code != 200:
        raise AssertionError(f"Login failed: {response.status_code} {response.content}")
    return client, response.json()["csrfToken"]


def csrf_json(client, method, path, body, token):
    return getattr(client, method)(
        path,
        data=json.dumps(body),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
    )
