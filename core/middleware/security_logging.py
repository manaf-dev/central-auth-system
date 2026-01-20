"""
Middleware for logging security-related events.
"""

import logging

from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.dispatch import receiver
from django.utils.deprecation import MiddlewareMixin

security_logger = logging.getLogger("security")


class SecurityLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log security events.

    Logs:
    - Failed authentication attempts
    - Suspicious request patterns
    - Token operations
    - Permission denials
    """

    def process_response(self, request, response):
        """Log security events based on response"""

        # Log 401 Unauthorized responses
        if response.status_code == 401:
            self.log_unauthorized_access(request)

        # Log 403 Forbidden responses
        elif response.status_code == 403:
            self.log_forbidden_access(request)

        # Log suspicious patterns
        self.check_suspicious_patterns(request, response)

        return response

    def log_unauthorized_access(self, request):
        """Log unauthorized access attempts"""
        security_logger.warning(
            f"Unauthorized access attempt: {request.method} {request.path}",
            extra={
                "event_type": "unauthorized_access",
                "method": request.method,
                "path": request.path,
                "ip_address": self.get_client_ip(request),
                "user_agent": request.META.get("HTTP_USER_AGENT", "Unknown"),
                "referer": request.META.get("HTTP_REFERER", "Unknown"),
            },
        )

    def log_forbidden_access(self, request):
        """Log forbidden access attempts"""
        security_logger.warning(
            f"Forbidden access attempt: {request.method} {request.path}",
            extra={
                "event_type": "forbidden_access",
                "method": request.method,
                "path": request.path,
                "user": str(request.user) if hasattr(request, "user") else "Anonymous",
                "ip_address": self.get_client_ip(request),
                "user_agent": request.META.get("HTTP_USER_AGENT", "Unknown"),
            },
        )

    def check_suspicious_patterns(self, request, response):
        """Check for suspicious request patterns"""
        # Check for rapid requests from same IP (basic rate limit indicator)
        # This is a simple example - use proper rate limiting in production

        # Check for SQL injection attempts in query params
        query_string = request.META.get("QUERY_STRING", "")
        sql_injection_patterns = [
            "union select",
            "drop table",
            "1=1",
            "'; drop",
            "exec(",
            "script>",
            "<iframe",
        ]

        for pattern in sql_injection_patterns:
            if pattern.lower() in query_string.lower():
                security_logger.critical(
                    f"Potential SQL injection attempt: {request.path}",
                    extra={
                        "event_type": "sql_injection_attempt",
                        "method": request.method,
                        "path": request.path,
                        "query_string": query_string,
                        "ip_address": self.get_client_ip(request),
                        "user_agent": request.META.get("HTTP_USER_AGENT", "Unknown"),
                    },
                )
                break

    @staticmethod
    def get_client_ip(request):
        """Extract client IP from request"""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0].strip()
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip


# Signal receivers for auth events
@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Log successful user login"""
    security_logger.info(
        f"User logged in: {user.email}",
        extra={
            "event_type": "user_login",
            "user_id": user.id,
            "email": user.email,
            "ip_address": SecurityLoggingMiddleware.get_client_ip(request),
            "user_agent": request.META.get("HTTP_USER_AGENT", "Unknown"),
        },
    )


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Log user logout"""
    if user:
        security_logger.info(
            f"User logged out: {user.email}",
            extra={
                "event_type": "user_logout",
                "user_id": user.id,
                "email": user.email,
                "ip_address": SecurityLoggingMiddleware.get_client_ip(request),
            },
        )


@receiver(user_login_failed)
def log_failed_login(sender, credentials, request, **kwargs):
    """Log failed login attempts"""
    security_logger.warning(
        f"Failed login attempt for: {credentials.get('email')}",
        extra={
            "event_type": "failed_login",
            "email": credentials.get("email"),
            "ip_address": SecurityLoggingMiddleware.get_client_ip(request)
            if request
            else "Unknown",
            "user_agent": request.META.get("HTTP_USER_AGENT", "Unknown")
            if request
            else "Unknown",
        },
    )


# Custom functions for logging specific security events
def log_token_issued(application, token_type="access"):
    """Log when a token is issued"""
    security_logger.info(
        f"Token issued: {token_type} for {application.app_name}",
        extra={
            "event_type": "token_issued",
            "token_type": token_type,
            "application_id": str(application.id),
            "application_name": application.app_name,
        },
    )


def log_token_refreshed(application):
    """Log when tokens are refreshed"""
    security_logger.info(
        f"Tokens refreshed for {application.app_name}",
        extra={
            "event_type": "token_refreshed",
            "application_id": str(application.id),
            "application_name": application.app_name,
        },
    )


def log_token_revoked(application, token_type="access", reason="manual"):
    """Log when a token is revoked"""
    security_logger.warning(
        f"Token revoked: {token_type} for {application.app_name}",
        extra={
            "event_type": "token_revoked",
            "token_type": token_type,
            "application_id": str(application.id),
            "application_name": application.app_name,
            "reason": reason,
        },
    )


def log_suspicious_activity(event_type, description, **kwargs):
    """Log suspicious activity"""
    security_logger.critical(
        f"Suspicious activity detected: {description}",
        extra={"event_type": event_type, "description": description, **kwargs},
    )


def log_application_registered(application, user):
    """Log when a new application is registered"""
    security_logger.info(
        f"New application registered: {application.app_name}",
        extra={
            "event_type": "application_registered",
            "application_id": str(application.id),
            "application_name": application.app_name,
            "registered_by": user.email if user else "Anonymous",
        },
    )
