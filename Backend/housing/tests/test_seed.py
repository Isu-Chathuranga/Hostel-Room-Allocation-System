from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from housing.models import Hostel, Room, Student, Allocation


@override_settings(DEBUG=True)
class SeedDemoTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.actor = User.objects.create_user(
            username="test_admin",
            is_staff=True,
            is_superuser=True
        )

    def test_seed_twice(self):

        # Run the demo command for the first time
        call_command(
            "seed_demo",
            actor=self.actor.username,
            stdout=StringIO()
        )

        # Verify the expected record counts
        self.assertEqual(Hostel.objects.count(), 2)
        self.assertEqual(Room.objects.count(), 16)
        self.assertEqual(Student.objects.count(), 46)

        self.assertEqual(
            Allocation.objects.filter(ended_at__isnull=True).count(),
            41
        )

        # Save the original database records
        models = [Hostel, Room, Student, Allocation]

        before = {
            model: list(model.objects.order_by("pk").values())
            for model in models
        }

        # Run the same command again
        call_command(
            "seed_demo",
            actor=self.actor.username,
            stdout=StringIO()
        )

        # Retrieve records after the second execution
        after = {
            model: list(model.objects.order_by("pk").values())
            for model in models
        }

        # Verify that all records remain unchanged
        self.assertEqual(before, after)

    def test_seed_mismatch(self):

        # Create the original demo records
        call_command(
            "seed_demo",
            actor=self.actor.username,
            stdout=StringIO()
        )

        # Find room 204 in Mahaweli Hall
        room = Room.objects.get(
            hostel__code="MH",
            number="204"
        )

        # Change the original room capacity
        room.capacity = 6
        room.save(update_fields=["capacity"])

        # Expect the command to reject modified data
        with self.assertRaises(CommandError):
            call_command(
                "seed_demo",
                actor=self.actor.username,
                stdout=StringIO()
            )

        # Verify that existing capacity was preserved
        room.refresh_from_db()
        self.assertEqual(room.capacity, 6)

    def test_seed_rollback(self):

        # Simulate an error during student assignment
        with patch(
            "housing.management.commands.seed_demo.assign",
            side_effect=RuntimeError("Forced allocation failure")
        ):

            # Expect the simulated error
            with self.assertRaises(RuntimeError):
                call_command(
                    "seed_demo",
                    actor=self.actor.username,
                    stdout=StringIO()
                )

        # Verify that no partial records remain
        self.assertEqual(Hostel.objects.count(), 0)
        self.assertEqual(Room.objects.count(), 0)
        self.assertEqual(Student.objects.count(), 0)
        self.assertEqual(Allocation.objects.count(), 0)