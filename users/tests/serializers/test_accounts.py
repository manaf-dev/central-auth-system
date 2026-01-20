from django.test import TestCase
from users.models.accounts import UserAccount
from users.serializers.accounts import UserAccountSerializer
import uuid


class UserAccountSerializerTests(TestCase):

    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="user@example.com",
            password="password123",
            first_name="John",
            last_name="Doe",
        )

    # -------------------------------
    # Serialization
    # -------------------------------
    def test_serializer_fields_excluded(self):
        serializer = UserAccountSerializer(instance=self.user)
        data = serializer.data

        # Excluded fields
        excluded_fields = [
            "id",
            "is_superuser",
            "is_staff",
            "date_joined",
            "last_login",
            "deleted_at",
            "is_deleted",
            "password",
        ]
        for field in excluded_fields:
            self.assertNotIn(field, data)

        # Included fields
        self.assertIn("email", data)
        self.assertIn("first_name", data)
        self.assertIn("last_name", data)
        self.assertIn("other_names", data)
        self.assertIn("profile_picture", data)
        self.assertIn("phone_number", data)
        self.assertIn("email_verified", data)
        self.assertIn("status", data)

    def test_serializer_output_values(self):
        serializer = UserAccountSerializer(instance=self.user)
        data = serializer.data
        self.assertEqual(data["email"], self.user.email)
        self.assertEqual(data["first_name"], self.user.first_name)
        self.assertEqual(data["last_name"], self.user.last_name)
        self.assertEqual(data["email_verified"], self.user.email_verified)
        self.assertEqual(data["status"], self.user.status)

    # -------------------------------
    # Validation (even if currently a pass-through)
    # -------------------------------
    def test_serializer_validation_passes_for_valid_data(self):
        data = {
            "email": "newuser@example.com",
            "first_name": "Alice",
            "last_name": "Smith",
        }
        serializer = UserAccountSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["email"], data["email"])
        self.assertEqual(serializer.validated_data["first_name"], data["first_name"])
        self.assertEqual(serializer.validated_data["last_name"], data["last_name"])

    def test_serializer_to_representation_returns_dict(self):
        serializer = UserAccountSerializer(instance=self.user)
        output = serializer.data
        self.assertIsInstance(output, dict)
        self.assertEqual(output["email"], self.user.email)
