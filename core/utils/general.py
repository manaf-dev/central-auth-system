import hashlib

OTP_LENGTH = 6


def hash_secret(secret: str) -> str:
    """
    Hash a secret using SHA-256.
    We use SHA-256 for client secrets because:
    - Fast verification is desirable for API authentication
    - Secrets are long and random (not user-chosen)
    """
    return hashlib.sha256(secret.encode()).hexdigest()
