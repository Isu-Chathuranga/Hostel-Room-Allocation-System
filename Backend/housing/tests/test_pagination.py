from django.test import TestCase

from housing.tests.factory import (
    load_fixture,
    make_admin,
    signed_in_client
)


class PaginationTests(TestCase):

    def setUp(self):
        self.admin = make_admin()
        self.client, self.token = signed_in_client(self.admin)
        self.fixture = load_fixture(actor=self.admin)

    def test_repeated_page_parameter(self):

        response = self.client.get(
            "/api/rooms/?page=1&page=2"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("page", response.json()["fields"])

    def test_repeated_page_size(self):

        response = self.client.get(
            "/api/rooms/?page_size=10&page_size=20"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("page_size", response.json()["fields"])

    def test_repeated_filter_parameter(self):

        response = self.client.get(
            "/api/rooms/?floor=1&floor=2"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("floor", response.json()["fields"])

    def test_empty_first_page(self):

        response = self.client.get(
            "/api/rooms/?q=NONEXISTENTROOM&page=1"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 0)
        self.assertEqual(response.json()["results"], [])

    def test_repeated_resident_page(self):

        room = self.fixture["rooms"][("MH", "204")]

        response = self.client.get(
            f"/api/rooms/{room.pk}/?residents_page=1&residents_page=2"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "residents_page",
            response.json()["fields"]
        )