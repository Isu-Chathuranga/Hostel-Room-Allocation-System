import json
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from housing.models import Allocation, Hostel, Room, Student
from housing.permissions import allows
from housing.selectors.availability import room_balances, summarize
from housing.selectors.directory import students
from housing.services.allocations import assign, check_out, transfer


class Command(BaseCommand):
    help = "Seed the fictional demo hostel data on a local debug database only."

    def add_arguments(self, parser):
        parser.add_argument("--actor", required=True, help="Username of an existing staff account")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is restricted to local DEBUG mode.")
        engine = settings.DATABASES["default"]["ENGINE"]
        if "sqlite" not in engine and "postgresql" not in engine:
            raise CommandError("seed_demo requires a local SQLite or PostgreSQL database.")

        actor = self.resolve_actor(options["actor"])
        spec_path = Path(settings.BASE_DIR).parent / "contracts" / "flow.json"
        if not spec_path.exists():
            raise CommandError(f"Shared fixture not found: {spec_path}")
        spec = json.loads(spec_path.read_text(encoding="utf-8"))["demo"]

        with transaction.atomic():
            existing = self.inspect_existing(spec)
            if existing == "complete":
                self.report()
                return
            if existing == "partial":
                raise CommandError(
                    "Existing records do not match the complete demo fixture; "
                    "refusing to mix fixture rows or reset live data."
                )
            self.seed(spec, actor)
            self.report()

    @staticmethod
    def resolve_actor(username):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.filter(username=username, is_active=True).first()
        if user is None:
            raise CommandError(f"Active staff account '{username}' does not exist.")
        if not allows(user, "allocations.write"):
            raise CommandError(f"Account '{username}' does not have permission to seed allocations.")
        return user

    @staticmethod
    def inspect_existing(spec):
        hostels = list(Hostel.objects.values_list("code", flat=True))
        rooms = list(Room.objects.values_list("number", "is_open"))
        student_codes = list(Student.objects.values_list("student_no", flat=True))
        active = Allocation.objects.filter(ended_at__isnull=True).count()
        ended = Allocation.objects.filter(ended_at__isnull=False).count()
        if not hostels and not rooms and not student_codes and not active and not ended:
            return "empty"
        expected_hostels = sorted(h["code"] for h in spec["hostels"])
        expected_rooms = sorted((r["number"], r["is_open"]) for r in spec["rooms"])
        expected_students = sorted(s["student_no"] for s in spec["students"])
        expected_active = sum(len(r["occupants"]) for r in spec["rooms"])
        if (
            sorted(hostels) == expected_hostels
            and sorted(rooms) == expected_rooms
            and sorted(student_codes) == expected_students
            and active == expected_active
            and ended == 2
        ):
            return "complete"
        return "partial"

    def seed(self, spec, actor):
        hostels = {}
        for entry in spec["hostels"]:
            hostels[entry["code"]] = Hostel.objects.create(code=entry["code"], name=entry["name"])

        rooms = {}
        for entry in spec["rooms"]:
            room = Room.objects.create(
                hostel=hostels[entry["hostel_code"]],
                number=entry["number"],
                floor=entry["floor"],
                capacity=entry["capacity"],
                is_open=entry["is_open"],
            )
            rooms[(entry["hostel_code"], entry["number"])] = room

        students = {}
        for entry in spec["students"]:
            students[entry["student_no"]] = Student.objects.create(
                student_no=entry["student_no"],
                full_name=entry["full_name"],
                is_active=True,
            )

        base = timezone.now() - timedelta(days=45)
        for entry in spec["rooms"]:
            room = rooms[(entry["hostel_code"], entry["number"])]
            for index, student_no in enumerate(entry["occupants"]):
                Allocation.objects.create(
                    student=students[student_no],
                    room=room,
                    started_at=base + timedelta(minutes=index),
                    assigned_by=actor,
                )

        flow = json.loads(
            (Path(settings.BASE_DIR).parent / "contracts" / "flow.json").read_text(encoding="utf-8")
        )["flow"]
        source = rooms[(flow["source_room"]["hostel_code"], flow["source_room"]["number"])]
        destination = rooms[(flow["destination_room"]["hostel_code"], flow["destination_room"]["number"])]
        kavya = students[flow["student_no"]]
        saved = assign(student_id=kavya.pk, room_id=source.pk, actor=actor)
        moved = transfer(
            allocation_id=saved["allocation"]["id"],
            room_id=destination.pk,
            actor=actor,
        )
        check_out(allocation_id=moved["allocation"]["id"], actor=actor)

    def report(self):
        meta = summarize(room_balances())
        summary = meta["summary"]
        active = Allocation.objects.filter(ended_at__isnull=True).count()
        needing = students(is_active=True, assigned=False).count()
        self.stdout.write(
            f"{Hostel.objects.count()} hostels, {Room.objects.count()} rooms, "
            f"{Student.objects.count()} students, {active} active stays, {needing} needing rooms."
        )
        self.stdout.write(
            f"Campus: {summary['occupied_beds']}/{summary['usable_beds']} occupied, "
            f"{summary['occupancy_percent']}% full."
        )
