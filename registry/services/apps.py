import logging
import secrets
import uuid
from secrets import compare_digest

from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.db import transaction

from core.middleware.security_logging import log_application_registered
from core.utils.performance_monitoring import log_performance
from registry.models.apps import Application, ApplicationStatus
from registry.selectors.apps import get_application_by_client_id
from registry.utils import decrypt_key
from users.selectors.accounts import get_user_by_id

logger = logging.getLogger(__name__)


def _is_password_hash(value: str) -> bool:
    try:
        identify_hasher(value)
        return True
    except Exception:
        return False


def _verify_client_secret(application: Application, provided_secret: str) -> bool:
    stored_value = application.client_secret_hash
    if not stored_value:
        return False

    # Preferred mode: one-way hash verification.
    if _is_password_hash(stored_value):
        return check_password(provided_secret, stored_value)

    # Backward compatibility: migrate legacy encrypted secret on successful auth.
    try:
        legacy_secret = decrypt_key(stored_value)
    except ValueError:
        return False

    if not compare_digest(legacy_secret, provided_secret):
        return False

    application.client_secret_hash = make_password(provided_secret)
    application.save(update_fields=["client_secret_hash", "updated_at"])
    return True


@log_performance("create_application")
@transaction.atomic
def create_application(
    name: str,
    created_by: uuid.UUID,
):
    """
    Create a new application with auto-generated credentials.

    Returns:
        Tuple of (Application instance, plain text client_secret)

    Note: The client_secret is only returned once during creation.
    It MUST be saved by the caller as it cannot be retrieved later.
    The stored client_secret is one-way hashed for security.
    """

    # Generate plain secret for user (returned once)
    plain_client_secret = secrets.token_urlsafe(64)
    secret_hash = make_password(plain_client_secret)

    application = Application.objects.create(
        name=name,
        client_secret_hash=secret_hash,
        status=ApplicationStatus.ACTIVE,
        created_by=created_by,
    )
    user = get_user_by_id(user_id=created_by)
    log_application_registered(application=application, user=user)

    return application, plain_client_secret


@log_performance("delete_application")
@transaction.atomic
def delete_application(client_id: uuid.UUID) -> bool:
    """
    Soft delete an application.
    - Changes status to DELETED
    """
    application = get_application_by_client_id(client_id)
    if not application:
        return False

    application.status = ApplicationStatus.DELETED
    application.save(update_fields=["status", "updated_at"])

    return True


@log_performance("authenticate_application")
def authenticate_application(client_id: str, client_secret: str):
    """
    Verify application credentials.

    Checks:
    1. Application exists and is active
    2. Secret matches current secret (by decrypting the stored secret and comparing)

    Returns:
        Tuple of (is_valid, Application or None)
    """
    application = get_application_by_client_id(client_id)
    if not application:
        logger.warning(
            "Application authentication failed: Invalid client_id %s", client_id
        )
        return (False, None, "Invalid client credentials")

    if not _verify_client_secret(application, client_secret):
        logger.warning(
            "Application authentication failed for client_id %s: Invalid client_secret",
            client_id,
        )
        return (False, None, "Invalid client credentials")

    if application.status != ApplicationStatus.ACTIVE:
        logger.warning(
            "Application authentication failed for client_id %s: Application not active",
            client_id,
        )
        return False, None, "Application is not active"

    return (True, application, None)
