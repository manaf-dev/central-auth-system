from django.test import TestCase
from rest_framework.exceptions import NotAcceptable
from rest_framework.test import APIRequestFactory

from users.models.accounts import UserAccount
from users.views.accounts import UserViewset


class UserViewsetTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = UserViewset.as_view(
            {
                "get": "list_users",
            }
        )
        self.user = UserAccount.objects.create_user(
            email="user@example.com",
            password="password123",
            first_name="John",
            last_name="Doe",
        )
        self.viewset = UserViewset()

    # -------------------------------
    # list_users
    # -------------------------------
    def test_list_users_returns_all_users(self):
        request = self.factory.get("/users/")
        response = self.viewset.list_users(request)

        self.assertEqual(response.status_code, 200)
        data = response.data
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["email"], self.user.email)

    # -------------------------------
    # retrieve_account
    # -------------------------------
    def test_retrieve_account_success(self):
        request = self.factory.get(f"/users/{self.user.id}/")
        response = self.viewset.retrieve_account(request, user_id=self.user.id)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertEqual(response.data["first_name"], self.user.first_name)
        self.assertEqual(response.data["last_name"], self.user.last_name)

    def test_retrieve_account_user_not_found(self):
        request = self.factory.get("/users/non-existent-id/")
        with self.assertRaises(NotAcceptable) as context:
            self.viewset.retrieve_account(request, user_id="non-existent-id")
        self.assertIn("User not found", str(context.exception))
