import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.exceptions import AuthenticationFailed

from core.utils.exceptions import UnprocessableEntityException, UnverifiedAccount
from core.utils.performance_monitoring import log_performance
from core.utils.scripts import generate_otp
from users.models.accounts import UserAccount, UserRole, UserRoleAssignment, UserStatus
from users.selectors.accounts import get_user_by_email
from users.serializers.accounts import UserAccountSerializer
from users.services.verification import create_verification_token

USERMODEL = get_user_model()
logger = logging.getLogger(__name__)


@log_performance("create_user_account")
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

    except Exception as e:
        logger.error("User account creation failed for email %s: %s", email, e)
        context = {"detail": "Account creation failed", "errors": [str(e)]}
        raise UnprocessableEntityException(context)

    logger.info("Successfully created user account for email %s", email)
    return user, otp


@log_performance("authenticate_user")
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
        logger.warning(
            "Authentication failed for email %s: Invalid password", email
        )
        context = {
            "detail": "invalid_credentials",
        }
        raise AuthenticationFailed

    logger.info("User authenticated successfully for email %s", email)
    return user


@log_performance("create_account_serializer")
def create_account(data: dict):
    """ """
    serializer = UserAccountSerializer(data=data)
    if serializer.is_valid():
        serializer.save()
        return serializer.data, None
    return None, serializer.errors


@log_performance("update_user_serializer")
def update_user(data: dict, instance: UserAccount):
    serializer = UserAccountSerializer(data=data, instance=instance, partial=True)
    if serializer.is_valid():
        serializer.save()
        return serializer.data
    return None


@log_performance("add_role_to_user")
def add_role_to_user(user: UserAccount, role: str):
    """Add role to user"""
    UserRoleAssignment.objects.create(user=user, role=role)
    return user
