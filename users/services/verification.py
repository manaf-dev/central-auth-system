import logging
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import NotAcceptable

from core.utils.exceptions import AlreadyReported
from core.utils.performance_monitoring import log_performance
from core.utils.scripts import generate_otp
from users.models.accounts import UserStatus
from users.models.verification import PasswordResetToken, VerificationToken
from users.selectors.accounts import get_user_by_email
from users.selectors.verification import (
    get_password_reset_token,
    get_verification_token,
)
from users.serializers.verification import (
    PasswordResetTokenSerializer,
    VerificationTokenSerializer,
)

logger = logging.getLogger(__name__)


@log_performance("create_password_reset_token")
def create_password_reset_token(email: str):
    """Create password reset token object"""
    user = get_user_by_email(email)
    if not user:
        logger.warning(
            "Password reset token creation failed: User not found for email %s", email
        )
        return None, None

    otp = generate_otp()
    token = get_password_reset_token(email)
    now = timezone.now()
    expiry = now + timedelta(minutes=10)
    if token:
        token.otp = otp
        token.time_generated = now
        token.expiry_date = expiry
        token.save(update_fields=["otp", "time_generated", "expiry_date"])
    else:
        PasswordResetToken.objects.create(
            email=email,
            otp=otp,
            time_generated=now,
            expiry_date=expiry,
        )
    logger.info("Password reset token created for email %s", email)
    return user, otp


@log_performance("reset_password")
def reset_password(email: str, otp: str, new_password: str):
    """Reset password"""
    reset_token = get_password_reset_token(email)
    if not reset_token:
        logger.warning(
            "Password reset failed for email %s: No valid reset token found", email
        )
        context = {"detail": "Request a new password reset token"}
        raise NotAcceptable(context)

    if otp != reset_token.otp:
        logger.warning("Password reset failed for email %s: Invalid OTP", email)
        context = {"detail": "Invalid password reset token"}
        raise NotAcceptable(context)

    if timezone.now() >= reset_token.expiry_date:
        logger.warning("Password reset failed for email %s: Token expired", email)
        context = {"detail": "Password reset token expired"}
        raise NotAcceptable(context)

    user = get_user_by_email(email)
    user.set_password(new_password)
    user.save()
    reset_token.delete()
    logger.info("Password successfully reset for email %s", email)
    return user


@log_performance("update_password_reset_token")
def update_password_reset_token(data: dict, token_object: PasswordResetToken):
    """Update verfication token object"""
    data["time_generated"] = timezone.now()
    serializer = PasswordResetTokenSerializer(
        data=data, instance=token_object, partial=True
    )
    if serializer.is_valid():
        serializer.save()
        return serializer.data
    return False


@log_performance("create_verification_token")
def create_verification_token(email: str, pin: str):
    """Create verification token object"""
    token = get_verification_token(email)
    now = timezone.now()
    expiry = now + timedelta(minutes=10)
    if not token:
        VerificationToken.objects.create(
            email=email,
            otp=pin,
            time_generated=now,
            expiry_date=expiry,
        )
        logger.info("Verification token created for email %s", email)
        return True

    token.otp = pin
    token.time_generated = now
    token.expiry_date = expiry
    token.verified = False
    token.save(update_fields=["otp", "time_generated", "expiry_date", "verified"])
    logger.info("Verification token rotated for email %s", email)
    return True


@log_performance("update_verification_token")
def update_verification_token(data: dict, token_object: VerificationToken):
    """Update verfication token object"""
    data["time_generated"] = timezone.now()
    data["expiry_date"] = timezone.now() + timedelta(minutes=10)
    serializer = VerificationTokenSerializer(
        data=data, instance=token_object, partial=True
    )
    if serializer.is_valid():
        serializer.save()
        return serializer.data, None
    return None, serializer.errors


@log_performance("verify_email_token")
def verify_email_token(email: str, otp: str = None):
    """Common token verification logic"""
    token = get_verification_token(email)
    if not token:
        logger.warning(
            "Email verification failed for email %s: No token found", email
        )
        context = {"detail": "Request a new verification token"}
        raise NotAcceptable(context)

    if otp != token.otp:
        logger.warning("Email verification failed for email %s: Invalid OTP", email)
        context = {"detail": "Invalid verification code"}
        raise NotAcceptable(context)

    if timezone.now() >= token.expiry_date:
        logger.warning("Email verification failed for email %s: Token expired", email)
        context = {"detail": "Verification token expired"}
        raise NotAcceptable(context)

    if token.verified:
        logger.warning(
            "Email verification attempted for email %s: Token already verified",
            email,
        )
        context = {"detail": "Token already verified"}
        raise AlreadyReported(context)

    user = get_user_by_email(email)
    user.email_verified = True
    user.status = UserStatus.ACTIVE
    user.save()

    token.verified = True
    token.save()
    logger.info("Email successfully verified for %s", email)
    return True, user
