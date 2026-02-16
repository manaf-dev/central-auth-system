import base64

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from django.conf import settings
from django.http import JsonResponse


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def jwks_view(request):
    """
    JWKS for an RSA public key.
    For multiple keys (rotation), return multiple entries.
    """
    if not settings.CAS_JWT_PUBLIC_KEY_PEM:
        return JsonResponse(
            {"detail": "JWKS unavailable until RSA keys are generated."}, status=503
        )

    pub = serialization.load_pem_public_key(
        settings.CAS_JWT_PUBLIC_KEY_PEM.encode("utf-8"), backend=default_backend()
    )
    numbers = pub.public_numbers()
    jwk = {
        "kty": "RSA",
        "kid": settings.CAS_ACTIVE_KID,
        "use": "sig",
        "alg": "RS256",
        "n": _b64u(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")),
        "e": _b64u(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big")),
    }
    context = {"keys": [jwk]}
    return JsonResponse(context)
