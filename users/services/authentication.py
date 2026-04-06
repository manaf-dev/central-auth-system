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
    app = Application.objects.select_for_update().get(
        client_id=app_client_id, status=ApplicationStatus.ACTIVE
    )

    user, created = UserAccount.objects.get_or_create(
        email=email,
        defaults={
            "first_name": profile.get("first_name", ""),
            "last_name": profile.get("last_name", ""),
            "other_names": profile.get("other_names", ""),
            "phone_number": profile.get("phone_number", ""),
            "status": UserStatus.PENDING_VERIFICATION,
        },
    )
    if created:
        user.set_password(password)
        user.save()
        UserRoleAssignment.objects.get_or_create(user=user, role=UserRole.STANDARD_USER)
    elif not user.check_password(password):
        raise AuthenticationFailed("account_exists_invalid_credentials")

    # Existing CAS users must explicitly verify before app membership is ACTIVE.
    default_status = (
        UserApplicationStatus.ACTIVE
        if created
        else UserApplicationStatus.PENDING_APPROVAL
    )
    rel, _ = UserApplication.objects.get_or_create(
        user=user,
        application=app,
        defaults={"status": default_status},
    )
    if rel.status in (UserApplicationStatus.DELETED, UserApplicationStatus.REVOKED):
        rel.status = UserApplicationStatus.PENDING_APPROVAL
        rel.deleted_at = None
        rel.save(update_fields=["status", "deleted_at"])

    otp = generate_otp()
    create_verification_token(email, otp)

    return user, otp, app, rel.status


@transaction.atomic
def activate_user_membership_for_app(*, user_id, app_client_id: str) -> None:
    rel = UserApplication.objects.select_for_update().filter(
        user_id=user_id,
        application__client_id=app_client_id,
    ).first()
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
