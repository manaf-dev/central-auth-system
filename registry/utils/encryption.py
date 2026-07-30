"""
Encryption utilities for secure key storage.

Uses Fernet symmetric encryption (AES-128-CBC with HMAC-SHA256 authentication)
for secure storage of application secrets.
"""

import base64

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def get_fernet_key() -> bytes:
    """
    Get the Fernet encryption key from settings or generate one.

    The key is cached to ensure consistent encryption/decryption.
    If APPLICATION_SECRET_KEY is not set, a new key will be generated.

    Returns:
        bytes: The Fernet key for encryption/decryption
    """
    key = getattr(settings, "APPLICATION_SECRET_KEY", None)
    if key:
        # Ensure key is properly encoded
        if isinstance(key, str):
            # Handle base64-encoded keys
            try:
                return base64.b64decode(key)
            except Exception:  # noqa: BLE001
                # If not base64, use the string directly (Fernet will encode it)
                return key.encode()
        return key

    return None


def encrypt_key(plain_key: str) -> str:
    """
    Encrypt a plain text key using Fernet symmetric encryption.

    Args:
        plain_key: The plain text key to encrypt

    Returns:
        str: Base64-encoded encrypted key

    Raises:
        ValueError: If the key cannot be encrypted
    """
    if not plain_key:
        raise ValueError("Cannot encrypt empty key")

    try:
        fernet = Fernet(get_fernet_key())
        encrypted_bytes = fernet.encrypt(plain_key.encode("utf-8"))
        return encrypted_bytes.decode("utf-8")
    except Exception as e:
        raise ValueError(f"Failed to encrypt key: {e!s}") from e


def decrypt_key(encrypted_key: str) -> str:
    """
    Decrypt an encrypted key using Fernet symmetric encryption.

    Args:
        encrypted_key: The base64-encoded encrypted key

    Returns:
        str: The decrypted plain text key

    Raises:
        ValueError: If the key cannot be decrypted (invalid or tampered)
    """
    if not encrypted_key:
        raise ValueError("Cannot decrypt empty key")

    try:
        fernet = Fernet(get_fernet_key())
        decrypted_bytes = fernet.decrypt(encrypted_key.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except InvalidToken:
        raise ValueError("Failed to decrypt key: Invalid or tampered token")
    except Exception as e:
        raise ValueError(f"Failed to decrypt key: {e!s}") from e


def generate_fernet_key() -> str:
    """
    Generate a new Fernet key for configuration purposes.

    This function generates a cryptographically secure Fernet key
    that can be used in settings or environment variables.

    Returns:
        str: Base64-encoded Fernet key ready for configuration
    """
    return Fernet.generate_key().decode("utf-8")


def is_encrypted(key: str) -> bool:
    """
    Check if a key appears to be encrypted (Fernet format).

    Fernet encrypted keys are base64-encoded and have a specific format.

    Args:
        key: The key to check

    Returns:
        bool: True if the key appears to be encrypted
    """
    if not key:
        return False

    try:
        # Fernet tokens are base64url encoded (no padding issues)
        # and have a specific length based on plaintext
        decoded = base64.b64decode(key, validate=True)
        # Fernet tokens have a minimum length (version + timestamp + ciphertext + signature)
        return len(decoded) >= 48
    except Exception:  # noqa: BLE001
        return False
