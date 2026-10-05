import datetime

from django.test import TestCase

from users.models.verification import PasswordResetToken, VerificationToken
from users.serializers.verification import (
    PasswordResetTokenSerializer,
    VerificationTokenSerializer,
)


class VerificationSerializersTest(TestCase):
    def setUp(self):
        self.verification_token = VerificationToken.objects.create(
            email="verify@example.com",
            otp="123456",
            time_generated=datetime.datetime.now(),
            verified=False,
        )

        self.password_reset_token = PasswordResetToken.objects.create(
            email="reset@example.com",
            otp="654321",
            time_generated=datetime.datetime.now(),
        )

    # -------------------------------
    # VerificationTokenSerializer
    # -------------------------------
    def test_verification_token_serializer_fields_and_values(self):
        serializer = VerificationTokenSerializer(instance=self.verification_token)
        data = serializer.data

        # Check all fields exist
        self.assertIn("id", data)
        self.assertIn("email", data)
        self.assertIn("otp", data)
        self.assertIn("time_generated", data)
        self.assertIn("verified", data)
        self.assertIn("last_modified", data)
        self.assertIn("expiry_date", data)

        # Check values match instance
        self.assertEqual(data["email"], self.verification_token.email)
        self.assertEqual(data["otp"], self.verification_token.otp)
        self.assertEqual(data["verified"], self.verification_token.verified)

    def test_verification_token_serializer_many(self):
        serializer = VerificationTokenSerializer([self.verification_token], many=True)
        data = serializer.data
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["email"], self.verification_token.email)

    # -------------------------------
    # PasswordResetTokenSerializer
    # -------------------------------
    def test_password_reset_token_serializer_fields_and_values(self):
        serializer = PasswordResetTokenSerializer(instance=self.password_reset_token)
        data = serializer.data

        # Check all fields exist
        self.assertIn("id", data)
        self.assertIn("email", data)
        self.assertIn("otp", data)
        self.assertIn("time_generated", data)
        self.assertIn("expiry_date", data)

        # Check values match instance
        self.assertEqual(data["email"], self.password_reset_token.email)
        self.assertEqual(data["otp"], self.password_reset_token.otp)

    def test_password_reset_token_serializer_many(self):
        serializer = PasswordResetTokenSerializer(
            [self.password_reset_token], many=True
        )
        data = serializer.data
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["email"], self.password_reset_token.email)
