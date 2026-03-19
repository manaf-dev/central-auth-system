import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


class ApplicationTokenAuthentication(BaseAuthentication):
    """
    Authentication class for Application access tokens.

    Expected header format:
    Authorization: Bearer <access_token>
    """

    def authenticate(self, request):
        """
        Authenticate the request and return a two-tuple of (application, token).
        """
        header = request.headers.get("Authorization", "")
        if not header:
            return None

        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed("invalid_authorization_header")

        token = parts[1].strip()
        if not settings.CAS_JWT_PUBLIC_KEY_PEM:
            raise AuthenticationFailed("cas_public_key_not_configured")
        try:
            payload = jwt.decode(
                token,
                key=settings.CAS_JWT_PUBLIC_KEY_PEM,
                algorithms=["RS256"],
                audience="cas",
                issuer=settings.CAS_ISSUER,
                options={"require": ["exp", "iat", "iss", "sub", "aud"]},
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("app_token_expired")
        except jwt.PyJWTError:
            raise AuthenticationFailed("invalid_app_token")

        if payload.get("typ") != "app":
            raise AuthenticationFailed("invalid_token_type")

        request.app_client_id = payload["sub"]
        request.app_token_jti = payload.get("jti")
        return (None, token)
