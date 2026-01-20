import secrets
import string


def generate_password(length: int = 8) -> str:
    """
    Generate a secure random password.

    Args:
        length: Length of the password (default: 8)

    Returns:
        A secure random password string

    """

    return "".join(
        [secrets.choice(string.ascii_letters + string.digits) for _ in range(length)]
    )


def generate_otp(length: int = 6) -> str:
    """
    Generate a secure One-Time Password (OTP).

    Args:
        length: Length of the OTP (default: 6)

    Returns:
        A secure random OTP string

    Raises:
        ValueError: If length is less than 4 or greater than 20
    """

    if length < 4:
        raise ValueError("OTP length must be at least 4 characters")
    if length > 20:
        raise ValueError("OTP length must not exceed 20 characters")

    return "".join(secrets.choice(string.digits) for _ in range(length))
