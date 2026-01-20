from django.http import HttpRequest

from users.models.verification import PasswordResetToken, VerificationToken
from users.serializers.verification import (
    PasswordResetTokenSerializer,
    VerificationTokenSerializer,
)


def get_password_reset_token(email: str):
    """Get a password reset token object if it exists"""
    try:
        token = PasswordResetToken.objects.get(email=email)
    except PasswordResetToken.DoesNotExist:
        return None
    else:
        return token


def get_password_reset_token_info(
    token: PasswordResetToken, request: HttpRequest, many: bool = False
):
    """Returns data associated with a given a password reset token"""
    return PasswordResetTokenSerializer(
        token, context={"request": request}, many=many
    ).data


def get_verification_token(email: str):
    """Get an email verification token 'otp' object if it exists"""
    try:
        token = VerificationToken.objects.get(email=email)
    except VerificationToken.DoesNotExist:
        return None
    else:
        return token


def get_verification_token_info(
    token: VerificationToken, request: HttpRequest, many: bool = False
):
    """Returns data associated with a given a token"""

    return VerificationTokenSerializer(
        token, context={"request": request}, many=many
    ).data
