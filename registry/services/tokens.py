
from django.utils import timezone

from core.middleware.security_logging import (
    log_suspicious_activity,
    log_token_issued,
    log_token_refreshed,
)
from core.utils.exceptions import ValidationException
from core.utils.performance_monitoring import log_performance
from registry.models.apps import ApplicationStatus
from registry.models.tokens import AccessToken, RefreshToken
from registry.utils.generals import (
    APP_ACCESS_TOKEN_LIFETIME_HOURS,
    APP_REFRESH_TOKEN_LIFETIME_DAYS,
)


@log_performance("issue_tokens")
def issue_tokens(application):
    """
    Issue both access and refresh tokens for an application.

    Args:
        application: Application instance

    Returns:
        dict: {
            'access_token': str,
            'refresh_token': str,
            'token_type': 'Bearer',
            'expires_in': int (seconds),
            'refresh_expires_in': int (seconds)
        }
    """
    # Create refresh token first
    refresh_token = RefreshToken.create_token(
        application=application,
        expires_in_days=APP_REFRESH_TOKEN_LIFETIME_DAYS,
    )

    # Create access token linked to refresh token
    access_token = AccessToken.create_token(
        application=application,
        expires_in_hours=APP_ACCESS_TOKEN_LIFETIME_HOURS,
        refresh_token=refresh_token,
    )

    log_token_issued(application=application, token_type="access")
    log_token_issued(application=application, token_type="refresh")

    return {
        "access_token": access_token.token,
        "refresh_token": refresh_token.token,
        "token_type": "Bearer",
        "expires_in": APP_ACCESS_TOKEN_LIFETIME_HOURS * 3600,  # Convert to seconds
        "refresh_expires_in": APP_REFRESH_TOKEN_LIFETIME_DAYS * 86400,
    }


@log_performance("refresh_access_token")
def refresh_access_token(refresh_token_string):
    """
    Refresh access token using refresh token.

    This implements token rotation for security:
    - Old refresh token is revoked
    - New refresh token is issued
    - New access token is issued

    Args:
        refresh_token_string: Refresh token string

    Returns:
        dict: New token pair or None if invalid

    Raises:
        ValidationError: If refresh token is invalid, expired, or revoked
    """
    try:
        refresh_token = RefreshToken.objects.select_related("application").get(
            token=refresh_token_string
        )
    except RefreshToken.DoesNotExist:
        raise ValidationException("Invalid refresh token")

    # Check if token is revoked
    if refresh_token.revoked:
        # Token reuse detected! This is a security issue
        log_suspicious_activity(
            "revoked_token_reuse",
            f"Attempt to reuse revoked refresh token for application {refresh_token.application.app_name}",
            application_id=str(refresh_token.application.id),
        )
        raise ValidationException("Refresh token has been revoked")

    # Check if token is expired
    if refresh_token.is_expired():
        raise ValidationException("Refresh token has expired")

    # Check if application is still active
    if not refresh_token.application.status == ApplicationStatus.ACTIVE:
        raise ValidationException("Application is not active")

    # Update last used timestamp
    refresh_token.last_used = timezone.now()
    refresh_token.save(update_fields=["last_used"])

    AccessToken.objects.filter(refresh_token=refresh_token, revoked=False).update(
        revoked=True, revoked_at=timezone.now()
    )

    # Rotate refresh token (create new, revoke old)
    new_refresh_token = refresh_token.rotate()

    # Create new access token
    new_access_token = AccessToken.create_token(
        application=refresh_token.application,
        expires_in_hours=APP_ACCESS_TOKEN_LIFETIME_HOURS,
        refresh_token=new_refresh_token,
    )

    log_token_refreshed(application=refresh_token.application)

    return {
        "access_token": new_access_token.token,
        "refresh_token": new_refresh_token.token,
        "token_type": "Bearer",
        "expires_in": APP_ACCESS_TOKEN_LIFETIME_HOURS * 3600,
        "refresh_expires_in": APP_REFRESH_TOKEN_LIFETIME_DAYS * 86400,
    }
