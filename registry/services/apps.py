import logging
import secrets
import uuid

from django.db import transaction

from core.middleware.security_logging import log_application_registered
from core.utils.performance_monitoring import log_performance
from registry.models.apps import Application, ApplicationStatus
from registry.selectors.apps import get_application_by_client_id
from registry.utils import decrypt_key, encrypt_key
from users.selectors.accounts import get_user_by_id

logger = logging.getLogger(__name__)


@log_performance("create_application")
@transaction.atomic
def create_application(
    app_name: str,
    created_by: uuid.UUID,
):
    """
    Create a new application with auto-generated credentials.

    Returns:
        Tuple of (Application instance, plain text client_secret)

    Note: The client_secret is only returned once during creation.
    It MUST be saved by the caller as it cannot be retrieved later.
    The stored client_secret is encrypted for security.
    """

    # Generate plain secret for user (returned once)
    plain_client_secret = secrets.token_urlsafe(64)

    # Encrypt the secret before storing
    encrypted_client_secret = encrypt_key(plain_client_secret)

    application = Application.objects.create(
        name=app_name,
        client_secret_hash=encrypted_client_secret,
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

    # Decrypt the stored secret and compare with provided secret
    try:
        stored_secret = decrypt_key(application.client_secret_hash)
    except ValueError:
        logger.warning(
            "Application authentication failed for client_id %s: Failed to decrypt stored secret",
            client_id,
        )
        return (False, None, "Invalid client credentials")

    if stored_secret != client_secret:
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
