import threading
from unittest import skipUnless

from django.db import connection, connections
from django.test import TestCase, TransactionTestCase

from housing.exceptions import RoomFull, StudentAlreadyAllocated
from housing.models import Allocation
from housing.services.allocations import assign, transfer
from housing.tests.factory import load_fixture, make_admin


class AllocationAtomicityTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.fixture = load_fixture(actor=self.admin)

    def test_failed_actions_leave_occupancy_unchanged(self):
        kavya = self.fixture["students"]["ST-26-042"]
        destination = self.fixture["rooms"][("MH", "208")]
        full = self.fixture["rooms"][("MH", "201")]
        closed = self.fixture["rooms"][("MH", "211")]
        before = Allocation.objects.count()

        with self.assertRaises(RoomFull):
            assign(student_id=kavya.pk, room_id=full.pk, actor=self.admin)
        with self.assertRaises(Exception):
            assign(student_id=kavya.pk, room_id=closed.pk, actor=self.admin)
        with self.assertRaises(StudentAlreadyAllocated):
            assign(
                student_id=self.fixture["students"]["ST-26-011"].pk,
                room_id=destination.pk,
                actor=self.admin,
            )
        self.assertEqual(Allocation.objects.count(), before)
        self.assertEqual(Allocation.objects.filter(room=destination).count(), 0)
        self.assertFalse(Allocation.objects.filter(student=kavya).exists())

    def test_last_bed_can_be_assigned_and_next_student_is_blocked(self):
        room = self.fixture["rooms"][("MH", "204")]
        kavya = self.fixture["students"]["ST-26-042"]
        mihiri = self.fixture["students"]["ST-26-043"]

        first = assign(student_id=kavya.pk, room_id=room.pk, actor=self.admin)
        self.assertEqual(first["room"]["occupied"], 4)
        self.assertEqual(first["room"]["status"], "full")
        with self.assertRaises(RoomFull):
            assign(student_id=mihiri.pk, room_id=room.pk, actor=self.admin)
        self.assertEqual(Allocation.objects.filter(room=room, ended_at__isnull=True).count(), 4)
        self.assertFalse(Allocation.objects.filter(student=mihiri).exists())


@skipUnless(connection.vendor == "postgresql", "PostgreSQL row-level locking required")
class PostgresConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.admin = make_admin()
        self.fixture = load_fixture(actor=self.admin)

    def tearDown(self):
        connections.close_all()
        super().tearDown()

    def _run_threads(self, functions):
        errors = []
        results = []
        barrier = threading.Barrier(len(functions))

        def worker(func):
            try:
                barrier.wait()
                results.append(func())
            except Exception as exc:
                errors.append(exc)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=worker, args=(func,)) for func in functions]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
        self.assertFalse(any(thread.is_alive() for thread in threads))
        return results, errors

    def test_concurrent_assign_to_same_student_and_room(self):
        kavya = self.fixture["students"]["ST-26-042"]
        room = self.fixture["rooms"][("MH", "208")]

        results, errors = self._run_threads([
            lambda: assign(student_id=kavya.pk, room_id=room.pk, actor=self.admin),
            lambda: assign(student_id=kavya.pk, room_id=room.pk, actor=self.admin),
        ])
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], (StudentAlreadyAllocated, RoomFull))
        self.assertEqual(Allocation.objects.filter(student=kavya, ended_at__isnull=True).count(), 1)
        self.assertEqual(Allocation.objects.filter(room=room, ended_at__isnull=True).count(), 1)

    def test_opposing_transfers_lock_rooms_in_consistent_order(self):
        source = self.fixture["rooms"][("MH", "204")]
        destination = self.fixture["rooms"][("MH", "208")]
        first_stay = Allocation.objects.filter(room=source, ended_at__isnull=True).first()
        kavya = self.fixture["students"]["ST-26-042"]
        assigned = assign(student_id=kavya.pk, room_id=destination.pk, actor=self.admin)
        second_stay = assigned["allocation"]

        results, errors = self._run_threads([
            lambda: transfer(allocation_id=first_stay["id"], room_id=destination.pk, actor=self.admin),
            lambda: transfer(allocation_id=second_stay["id"], room_id=source.pk, actor=self.admin),
        ])
        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(Allocation.objects.filter(room=source, ended_at__isnull=True).count(), 3)
        self.assertEqual(Allocation.objects.filter(room=destination, ended_at__isnull=True).count(), 1)
