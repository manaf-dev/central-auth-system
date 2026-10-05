from django.core.exceptions import ValidationError
from django.http import HttpRequest

from users.models.accounts import UserAccount
from users.serializers.accounts import UserAccountSerializer


def get_users():
    return UserAccount.objects.all()


def get_user_by_id(user_id: str) -> UserAccount | None:
    """Retrieves a horux user account object by ID"""
    try:
        user = UserAccount.objects.get(id=user_id)
    except (UserAccount.DoesNotExist, ValidationError):
        return None
    else:
        return user


def get_user_by_email(email: str) -> UserAccount | None:
    """Retrieves user account object by email"""
    try:
        user = UserAccount.objects.get(email=email)
    except (UserAccount.DoesNotExist, ValidationError, ValueError):
        return None
    else:
        return user


def get_user_by_global_id(global_id: str) -> UserAccount | None:
    """Retrieves user account object by global_id"""
    try:
        user = UserAccount.objects.get(global_id=global_id)
    except (UserAccount.DoesNotExist, ValidationError, ValueError):
        return None
    else:
        return user


def user_info(request: HttpRequest, user: UserAccount, many: bool = False):
    """Retrieve user account info."""

    return UserAccountSerializer(user, many=many, context={"request": request}).data
