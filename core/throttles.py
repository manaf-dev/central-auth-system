from rest_framework.throttling import SimpleRateThrottle


class ClientTokenRateThrottle(SimpleRateThrottle):
    """
    Throttle app credential token requests by IP and client_id.
    """

    scope = "cas_client_token"

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        client_id = str((request.data or {}).get("client_id", "")).strip()
        key = f"{ident}:{client_id or 'unknown'}"
        return self.cache_format % {"scope": self.scope, "ident": key}


class UserAuthRateThrottle(SimpleRateThrottle):
    """
    Throttle user auth endpoints by IP + action + email when available.
    """

    scope = "cas_user_auth"

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        action = getattr(view, "action", "unknown")
        email = str((request.data or {}).get("email", "")).strip().lower()
        key = f"{ident}:{action}:{email or 'unknown'}"
        return self.cache_format % {"scope": self.scope, "ident": key}
