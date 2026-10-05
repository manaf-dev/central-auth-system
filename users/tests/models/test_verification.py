from django.test import TestCase
from django.utils import timezone

from users.models.verification import PasswordResetToken, VerificationToken


class VerificationTokenAdditionalTests(TestCase):
    def setUp(self):
        self.valid_token = VerificationToken.objects.create(
            email="valid@example.com",
            otp="111111",
            time_generated=timezone.now(),
            expiry_date=timezone.now() + timezone.timedelta(minutes=5),
        )

        self.expired_token = VerificationToken.objects.create(
            email="expired@example.com",
            otp="222222",
            time_generated=timezone.now() - timezone.timedelta(minutes=10),
            expiry_date=timezone.now() - timezone.timedelta(minutes=5),
        )

    def test_token_is_not_expired(self):
        """Token with future expiry_date is valid"""
        self.assertGreater(self.valid_token.expiry_date, timezone.now())

    def test_token_is_expired(self):
        """Token with past expiry_date is expired"""
        self.assertLess(self.expired_token.expiry_date, timezone.now())

    def test_unverified_tokens_query(self):
        """Can filter unverified tokens"""
        tokens = VerificationToken.objects.filter(verified=False)
        self.assertEqual(tokens.count(), 2)

    def test_mark_token_as_verified(self):
        """Token can be marked as verified"""
        self.valid_token.verified = True
        self.valid_token.save()
        self.valid_token.refresh_from_db()
        self.assertTrue(self.valid_token.verified)

    def test_otp_max_length(self):
        """OTP does not exceed max_length"""
        self.assertLessEqual(len(self.valid_token.otp), 20)


class PasswordResetTokenAdditionalTests(TestCase):
    def setUp(self):
        self.valid_token = PasswordResetToken.objects.create(
            email="reset_valid@example.com",
            otp="333333",
            time_generated=timezone.now(),
            expiry_date=timezone.now() + timezone.timedelta(minutes=10),
        )

        self.expired_token = PasswordResetToken.objects.create(
            email="reset_expired@example.com",
            otp="444444",
            time_generated=timezone.now() - timezone.timedelta(minutes=20),
            expiry_date=timezone.now() - timezone.timedelta(minutes=1),
        )

    def test_password_reset_token_is_not_expired(self):
        """Password reset token with future expiry is valid"""
        self.assertGreater(self.valid_token.expiry_date, timezone.now())

    def test_password_reset_token_is_expired(self):
        """Password reset token with past expiry is expired"""
        self.assertLess(self.expired_token.expiry_date, timezone.now())

    def test_multiple_tokens_for_same_email(self):
        """Same email can have multiple reset tokens"""
        PasswordResetToken.objects.create(
            email="reset_valid@example.com",
            otp="555555",
            time_generated=timezone.now(),
            expiry_date=timezone.now() + timezone.timedelta(minutes=10),
        )
        tokens = PasswordResetToken.objects.filter(email="reset_valid@example.com")
        self.assertEqual(tokens.count(), 2)

    def test_otp_max_length(self):
        """OTP length does not exceed max_length"""
        self.assertLessEqual(len(self.valid_token.otp), 20)
