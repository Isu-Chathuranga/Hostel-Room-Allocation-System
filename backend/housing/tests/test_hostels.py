from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from housing.models import Hostel, Room
from housing.serializers.hostel import hostel_row
from housing.services.inventory import Conflict, delete_hostel, save_hostel


def make_room(hostel, floor=2, number="1"):
    # CHECK: oyage Room model eke required fields walata galapenna wenas karanna
    return Room.objects.create(hostel=hostel, floor=floor, number=number, capacity=4)


class HostelTestCase(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user("admin1", password="x")
        # Permission helper eka mock karanawa. Real roles integration eke check karanna.
        for target in ("housing.services.inventory.require",):
            patcher = patch(target)
            patcher.start()
            self.addCleanup(patcher.stop)


class test_hostel_services(HostelTestCase):
    def save(self, **values):
        return save_hostel(actor=self.admin, values=values)

    def test_duplicate_code_ignores_case(self):
        self.save(code="mh", name="Mahaweli Hall")
        with self.assertRaises(Conflict):
            self.save(code=" MH ", name="Other")
        self.assertEqual(Hostel.objects.count(), 1)

    def test_delete_protects_hostel_with_rooms(self):
        hostel = self.save(code="mh", name="Mahaweli Hall")
        make_room(hostel)
        with self.assertRaises(Conflict):
            delete_hostel(actor=self.admin, instance_id=hostel.pk)
        self.assertTrue(Hostel.objects.filter(pk=hostel.pk).exists())
        self.assertEqual(Room.objects.count(), 1)

    def test_used_code_cannot_change(self):
        hostel = self.save(code="mh", name="Mahaweli Hall")
        make_room(hostel)
        with self.assertRaises(Conflict):
            save_hostel(actor=self.admin, values={"code": "zz"}, instance_id=hostel.pk)


class test_hostel_row(TestCase):
    hostel = SimpleNamespace(pk=1, code="MH", name="Mahaweli Hall")

    def test_empty_group(self):
        row = hostel_row(self.hostel, [])
        self.assertEqual(row["floors"], [])
        self.assertEqual(row["summary"]["room_count"], 0)
        self.assertIsNone(row["summary"]["occupancy_percent"])

    def test_sorted_distinct_floors(self):
        rooms = [SimpleNamespace(floor=f) for f in (3, 0, 3, 2)]
        with patch("housing.serializers.hostel.summarize", return_value={}):
            self.assertEqual(hostel_row(self.hostel, rooms)["floors"], [0, 2, 3])