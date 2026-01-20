import uuid
from django.test import TestCase, RequestFactory
from django.core.exceptions import ValidationError
from users.models.accounts import UserAccount
from users.selectors.accounts import (
    get_users,
    get_user_by_id,
    get_user_by_email,
    get_user_by_global_id,
    get_user_info,
)
from users.serializers.accounts import UserAccountSerializer

class UserSelectorsTest(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.user = UserAccount.objects.create_user(
            email="user@example.com",
            password="password123",
            first_name="John",
            last_name="Doe",
        )

    # -------------------------------
    # get_users
    # -------------------------------
    def test_get_users_returns_queryset(self):
        users = get_users()
        self.assertEqual(users.count(), 1)
        self.assertIn(self.user, users)

    # -------------------------------
    # get_user_by_id
    # -------------------------------
    def test_get_user_by_id_success(self):
        user = get_user_by_id(self.user.id)
        self.assertEqual(user, self.user)

    def test_get_user_by_id_invalid(self):
        user = get_user_by_id("invalid-id")
        self.assertIsNone(user)

    def test_get_user_by_id_non_existent(self):
        user = get_user_by_id(uuid.uuid4())
        self.assertIsNone(user)

    # -------------------------------
    # get_user_by_email
    # -------------------------------
    def test_get_user_by_email_success(self):
        user = get_user_by_email(self.user.email)
        self.assertEqual(user, self.user)

    def test_get_user_by_email_non_existent(self):
        user = get_user_by_email("unknown@example.com")
        self.assertIsNone(user)

    def test_get_user_by_email_invalid(self):
        user = get_user_by_email("not-an-email")
        self.assertIsNone(user)

    # -------------------------------
    # get_user_by_global_id
    # -------------------------------
    def test_get_user_by_global_id_success(self):
        user = get_user_by_global_id(str(self.user.global_id))
        self.assertEqual(user, self.user)

    def test_get_user_by_global_id_non_existent(self):
        user = get_user_by_global_id(str(uuid.uuid4()))
        self.assertIsNone(user)

    def test_get_user_by_global_id_invalid(self):
        user = get_user_by_global_id("invalid-uuid")
        self.assertIsNone(user)

    # -------------------------------
    # get_user_info
    # -------------------------------
    def test_get_user_info_single(self):
        request = self.factory.get("/fake-url/")
        data = get_user_info(request, self.user)

        self.assertIsInstance(data, dict)
        self.assertEqual(data["email"], self.user.email)
        self.assertEqual(data["first_name"], self.user.first_name)
        self.assertEqual(data["last_name"], self.user.last_name)

    def test_get_user_info_many(self):
        request = self.factory.get("/fake-url/")
        data = get_user_info(request, [self.user], many=True)

        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["email"], self.user.email)
        self.assertEqual(data[0]["first_name"], self.user.first_name)
        self.assertEqual(data[0]["last_name"], self.user.last_name)