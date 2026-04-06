import time
import uuid

import jwt
from django.conf import settings


def _require_private_key() -> str:
    if not settings.CAS_JWT_PRIVATE_KEY_PEM:
        raise RuntimeError(
            "CAS JWT private key is not configured. Generate private_key.pem/public_key.pem first."
        )
    return settings.CAS_JWT_PRIVATE_KEY_PEM


def issue_access_token(*, user_id: str, app_client_id: str) -> str:
    now = int(time.time())
    payload = {
        "iss": settings.CAS_ISSUER,
        "sub": str(user_id),  # CAS global user id
        "aud": app_client_id,  # app client_id
        "iat": now,
        "exp": now + settings.CAS_ACCESS_TOKEN_TTL_SECONDS,
        "jti": str(uuid.uuid4()),
        "typ": "user",
    }
    headers = {"kid": settings.CAS_ACTIVE_KID, "typ": "JWT"}
    return jwt.encode(
        payload, _require_private_key(), algorithm="RS256", headers=headers
    )


def issue_app_token(*, app_client_id: str) -> str:
    """
    Token used by sub-app backends to call CAS APIs (client credentials style).
    """
    now = int(time.time())
    payload = {
        "iss": settings.CAS_ISSUER,
        "sub": str(app_client_id),  # subject is the app itself
        "aud": "cas",
        "iat": now,
        "exp": now + settings.CAS_APP_TOKEN_TTL_SECONDS,
        "jti": str(uuid.uuid4()),
        "typ": "app",
    }
    headers = {"kid": settings.CAS_ACTIVE_KID, "typ": "JWT"}
    return jwt.encode(
        payload, _require_private_key(), algorithm="RS256", headers=headers
    )
