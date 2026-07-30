import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.exceptions import AuthenticationFailed

from core.utils.exceptions import UnprocessableEntityException, UnverifiedAccount
from core.utils.scripts import generate_otp
from users.models.accounts import UserAccount, UserRole, UserRoleAssignment, UserStatus
from users.selectors.accounts import get_user_by_email
from users.serializers.accounts import UserAccountSerializer
from users.services.verification import create_verification_token

USERMODEL = get_user_model()
logger = logging.getLogger(__name__)


@transaction.atomic
def create_user_account(email: str, password: str, **kwargs):
    """Create and return user"""
    try:
        user = USERMODEL.objects.create_user(email=email, password=password, **kwargs)
        otp = generate_otp()
        token_created = create_verification_token(email, otp)
        if not token_created:
            raise UnprocessableEntityException("Failed to create user account")

        if kwargs.get("is_staff"):
            user = add_role_to_user(user, UserRole.EMPLOYEE)
        else:
            user = add_role_to_user(user, UserRole.STANDARD_USER)

    except Exception as e:  # noqa: BLE001
        logger.error("User account creation failed for email %s: %s", email, e)
        context = {"detail": "Account creation failed"}
        raise UnprocessableEntityException(context)

    logger.info("Successfully created user account for email %s", email)
    return user, otp


def authenticate_user(email: str, password: str):
    """Authenticate user"""
    user = get_user_by_email(email)
    if not user or user.is_deleted:
        logger.warning("Authentication failed for email %s: User not found", email)
        raise AuthenticationFailed

    if not user.email_verified:
        context = {
            "detail": ["unverified_account"],
        }
        raise UnverifiedAccount(context)

    if user.status != UserStatus.ACTIVE:
        logger.warning("Authentication failed for email %s: User inactive", email)
        context = {
            "detail": "user_not_active",
        }
        raise AuthenticationFailed(context)

    if not user.check_password(password):
        logger.warning("Authentication failed for email %s: Invalid password", email)
        context = {
            "detail": "invalid_credentials",
        }
        raise AuthenticationFailed

    logger.info("User authenticated successfully for email %s", email)
    return user


def create_account(data: dict):
    """Create a new user account and return the serialized data"""
    serializer = UserAccountSerializer(data=data)
    if serializer.is_valid():
        serializer.save()
        return serializer.data, None
    return None, serializer.errors


def update_user(data: dict, instance: UserAccount):
    serializer = UserAccountSerializer(data=data, instance=instance, partial=True)
    if serializer.is_valid():
        serializer.save()
        return serializer.data
    return None


def add_role_to_user(user: UserAccount, role: str):
    """Add role to user"""
    UserRoleAssignment.objects.create(user=user, role=role)
    return user
