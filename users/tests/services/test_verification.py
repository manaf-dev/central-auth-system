from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import NotAcceptable

from core.utils.exceptions import AlreadyReported
from users.models.accounts import UserAccount
from users.models.verification import PasswordResetToken, VerificationToken
from users.services.verification import (
    create_password_reset_token,
    create_verification_token,
    reset_password,
    update_password_reset_token,
    update_verification_token,
    verify_email_token,
)


class VerificationServicesTest(TestCase):
    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="user@example.com",
            password="oldpassword",
            first_name="John",
            last_name="Doe",
        )

        self.verification_token = VerificationToken.objects.create(
            email=self.user.email,
            otp="123456",
            time_generated=timezone.now(),
            expiry_date=timezone.now() + timedelta(minutes=10),
            verified=False,
        )

        self.password_reset_token = PasswordResetToken.objects.create(
            email=self.user.email,
            otp="654321",
            time_generated=timezone.now(),
            expiry_date=timezone.now() + timedelta(minutes=10),
        )

    # -------------------------------
    # create_password_reset_token
    # -------------------------------
    @patch("users.services.verification.generate_otp")
    def test_create_password_reset_token_success(self, mock_generate_otp):
        mock_generate_otp.return_value = "000000"
        user, otp = create_password_reset_token(self.user.email)
        self.assertEqual(user, self.user)
        self.assertEqual(otp, "000000")
        token = PasswordResetToken.objects.get(email=self.user.email, otp="000000")
        self.assertIsNotNone(token)

    def test_create_password_reset_token_no_user(self):
        user, otp = create_password_reset_token("unknown@example.com")
        self.assertIsNone(user)
        self.assertIsNone(otp)

    # -------------------------------
    # reset_password
    # -------------------------------
    def test_reset_password_success(self):
        new_password = "newsecurepassword"
        user = reset_password(self.user.email, "654321", new_password)
        self.assertTrue(user.check_password(new_password))
        # token should be deleted
        self.assertFalse(
            PasswordResetToken.objects.filter(email=self.user.email).exists()
        )

    def test_reset_password_wrong_otp(self):
        with self.assertRaises(NotAcceptable) as context:
            reset_password(self.user.email, "wrongotp", "newpassword")
        self.assertIn("Invalid password reset token", str(context.exception))

    def test_reset_password_expired_token(self):
        self.password_reset_token.expiry_date = timezone.now() - timedelta(minutes=1)
        self.password_reset_token.save()
        with self.assertRaises(NotAcceptable) as context:
            reset_password(self.user.email, "654321", "newpassword")
        self.assertIn("Password reset token expired", str(context.exception))

    def test_reset_password_no_token(self):
        self.password_reset_token.delete()
        with self.assertRaises(NotAcceptable) as context:
            reset_password(self.user.email, "654321", "newpassword")
        self.assertIn("Request a new password reset token", str(context.exception))

    # -------------------------------
    # update_password_reset_token
    # -------------------------------
    def test_update_password_reset_token_success(self):
        data = {"otp": "999999"}
        updated = update_password_reset_token(data, self.password_reset_token)
        self.assertEqual(updated["otp"], "999999")
        self.assertIsNotNone(updated["time_generated"])

    # -------------------------------
    # create_verification_token
    # -------------------------------
    def test_create_verification_token_new(self):
        email = "newuser@example.com"
        result = create_verification_token(email, "111111")
        self.assertTrue(result)
        token = VerificationToken.objects.get(email=email)
        self.assertEqual(token.otp, "111111")

    def test_create_verification_token_existing(self):
        result = create_verification_token(self.user.email, "222222")
        self.assertFalse(result)  # should not create duplicate

    # -------------------------------
    # update_verification_token
    # -------------------------------
    def test_update_verification_token_success(self):
        data = {"otp": "777777"}
        updated, errors = update_verification_token(data, self.verification_token)
        self.assertEqual(updated["otp"], "777777")
        self.assertIsNone(errors)

    def test_update_verification_token_invalid(self):
        # force invalid by giving empty email
        data = {"email": ""}
        updated, errors = update_verification_token(data, self.verification_token)
        self.assertIsNone(updated)
        self.assertIn("email", errors)

    # -------------------------------
    # verify_email_token
    # -------------------------------
    def test_verify_email_token_success(self):
        result, user = verify_email_token(self.user.email, "123456")
        self.assertTrue(result)
        self.assertTrue(user.email_verified)
        token = VerificationToken.objects.get(email=self.user.email)
        self.assertTrue(token.verified)

    def test_verify_email_token_wrong_otp(self):
        with self.assertRaises(NotAcceptable) as context:
            verify_email_token(self.user.email, "wrongotp")
        self.assertIn("Invalid verification code", str(context.exception))

    def test_verify_email_token_expired(self):
        self.verification_token.expiry_date = timezone.now() - timedelta(minutes=1)
        self.verification_token.save()
        with self.assertRaises(NotAcceptable) as context:
            verify_email_token(self.user.email, "123456")
        self.assertIn("Verification token expired", str(context.exception))

    def test_verify_email_token_already_verified(self):
        self.verification_token.verified = True
        self.verification_token.save()
        with self.assertRaises(AlreadyReported) as context:
            verify_email_token(self.user.email, "123456")
        self.assertIn("Token already verified", str(context.exception))

    def test_verify_email_token_no_token(self):
        self.verification_token.delete()
        with self.assertRaises(NotAcceptable) as context:
            verify_email_token(self.user.email, "123456")
        self.assertIn("Request a new verification token", str(context.exception))
