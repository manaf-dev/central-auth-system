import datetime

from django.test import RequestFactory, TestCase

from users.models.verification import PasswordResetToken, VerificationToken
from users.selectors.verification import (
    get_password_reset_token,
    get_password_reset_token_info,
    get_verification_token,
    get_verification_token_info,
)


class VerificationSelectorsTest(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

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
    # get_verification_token
    # -------------------------------
    def test_get_verification_token_success(self):
        token = get_verification_token("verify@example.com")
        self.assertEqual(token, self.verification_token)

    def test_get_verification_token_not_found(self):
        token = get_verification_token("unknown@example.com")
        self.assertIsNone(token)

    # -------------------------------
    # get_verification_token_info
    # -------------------------------
    def test_get_verification_token_info_single(self):
        request = self.factory.get("/fake-url/")
        data = get_verification_token_info(self.verification_token, request)

        self.assertIsInstance(data, dict)
        self.assertEqual(data["email"], self.verification_token.email)
        self.assertEqual(data["otp"], self.verification_token.otp)
        self.assertIn("verified", data)

    def test_get_verification_token_info_many(self):
        request = self.factory.get("/fake-url/")
        data = get_verification_token_info(
            [self.verification_token], request, many=True
        )

        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["email"], self.verification_token.email)

    # -------------------------------
    # get_password_reset_token
    # -------------------------------
    def test_get_password_reset_token_success(self):
        token = get_password_reset_token("reset@example.com")
        self.assertEqual(token, self.password_reset_token)

    def test_get_password_reset_token_not_found(self):
        token = get_password_reset_token("unknown@example.com")
        self.assertIsNone(token)

    # -------------------------------
    # get_password_reset_token_info
    # -------------------------------
    def test_get_password_reset_token_info_single(self):
        request = self.factory.get("/fake-url/")
        data = get_password_reset_token_info(self.password_reset_token, request)

        self.assertIsInstance(data, dict)
        self.assertEqual(data["email"], self.password_reset_token.email)
        self.assertEqual(data["otp"], self.password_reset_token.otp)

    def test_get_password_reset_token_info_many(self):
        request = self.factory.get("/fake-url/")
        data = get_password_reset_token_info(
            [self.password_reset_token], request, many=True
        )

        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["email"], self.password_reset_token.email)
