import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from core.utils.scripts import generate_otp
from registry.models.apps import (
    Application,
    ApplicationStatus,
    UserApplication,
    UserApplicationStatus,
)
from users.models.accounts import UserAccount, UserRole, UserRoleAssignment, UserStatus
from users.models.authentication import RefreshToken
from users.services.verification import create_verification_token


@transaction.atomic
def signup_user_for_app(*, app_client_id: str, email: str, password: str, **profile):
    """
    Signup or register a user for an application.

    Uses email as the unique CAS identifier for users. A single user account can be
    associated with multiple applications through UserApplication relations.

    Args:
        app_client_id: The client ID of the application
        email: Email address (unique identifier for CAS users)
        password: User's password
        **profile: Additional user profile data (first_name, last_name, other_names, phone_number)

    Returns:
        tuple: (user, otp, app, app_membership_status)
    """
    app = Application.objects.get(
        client_id=app_client_id, status=ApplicationStatus.ACTIVE
    )

    # Check if user exists on CAS (using email as unique identifier)
    user_exists = UserAccount.objects.filter(email=email).exists()

    if user_exists:
        # User exists: retrieve user
        user = UserAccount.objects.get(email=email)

        # Check if user already has relation with this application
        existing_rel = UserApplication.objects.filter(
            user=user,
            application=app,
        ).first()

        if existing_rel:
            # User already has relation with this app, raise error
            raise AuthenticationFailed("user_already_exists_for_app")
        else:
            # User has no relation with this app: create pending relation
            rel = UserApplication.objects.create(
                user=user,
                application=app,
                status=UserApplicationStatus.PENDING_APPROVAL,
            )
    else:
        # New user: create account with profile information
        user = UserAccount.objects.create(
            email=email,
            first_name=profile.get("first_name", ""),
            last_name=profile.get("last_name", ""),
            other_names=profile.get("other_names", ""),
            phone_number=profile.get("phone_number", ""),
            status=UserStatus.PENDING_VERIFICATION,
        )
        user.set_password(password)
        user.save()
        UserRoleAssignment.objects.get_or_create(user=user, role=UserRole.STANDARD_USER)

        # Create app relation with ACTIVE status for new users
        rel = UserApplication.objects.create(
            user=user,
            application=app,
            status=UserApplicationStatus.ACTIVE,
        )

    # Generate and store OTP for email verification
    otp = generate_otp()
    create_verification_token(email, otp)

    return user, otp, app, rel.status


@transaction.atomic
def activate_user_membership_for_app(*, user_id, app_client_id: str) -> None:
    rel = (
        UserApplication.objects.select_for_update()
        .filter(
            user_id=user_id,
            application__client_id=app_client_id,
        )
        .first()
    )
    if not rel:
        return

    if rel.status != UserApplicationStatus.ACTIVE:
        rel.status = UserApplicationStatus.ACTIVE
        rel.deleted_at = None
        rel.save(update_fields=["status", "deleted_at"])


def _sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def mint_refresh_token(*, user_id, app_client_id) -> tuple[str, str, timezone.datetime]:
    """
    Returns (raw_refresh_token, refresh_token_hash, expires_at)
    """
    raw = secrets.token_urlsafe(48)  # high entropy
    token_hash = _sha256_hex(raw)
    expires_at = timezone.now() + timedelta(days=settings.CAS_REFRESH_TOKEN_TTL_DAYS)
    return raw, token_hash, expires_at


def store_refresh_token(
    *, user_id, app_client_id, token_hash, expires_at
) -> RefreshToken:
    return RefreshToken.objects.create(
        user_id=user_id,
        app_client_id=app_client_id,
        token_hash=token_hash,
        expires_at=expires_at,
    )


def refresh_token(*, raw_token, client_id):
    token_hash = _sha256_hex(raw_token)
    with transaction.atomic():
        rt = (
            RefreshToken.objects.select_for_update()
            .filter(token_hash=token_hash, app_client_id=client_id)
            .first()
        )

        if not rt:
            raise AuthenticationFailed("invalid_refresh_token")

        if rt.revoked:
            # Token replay/reuse detected - revoke all active tokens in this app session family.
            RefreshToken.objects.filter(
                user_id=rt.user_id,
                app_client_id=client_id,
                revoked=False,
            ).update(revoked=True, revoked_at=timezone.now())
            raise AuthenticationFailed("refresh_token_reuse_detected")

        if rt.expires_at <= timezone.now():
            raise AuthenticationFailed("refresh_token_expired")

        rt.revoked = True
        rt.revoked_at = timezone.now()
        rt.last_used_at = timezone.now()

        new_raw, new_hash, new_exp = mint_refresh_token(
            user_id=rt.user_id, app_client_id=client_id
        )
        rt.replaced_by_hash = new_hash
        rt.save(
            update_fields=[
                "revoked",
                "revoked_at",
                "last_used_at",
                "replaced_by_hash",
            ]
        )

        store_refresh_token(
            user_id=rt.user_id,
            app_client_id=client_id,
            token_hash=new_hash,
            expires_at=new_exp,
        )

        return new_raw, rt.user_id
