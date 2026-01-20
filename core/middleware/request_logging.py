"""
Middleware for logging all API requests and responses.
Tracks request details, response times, and errors.
"""

import json
import logging
import time

from django.conf import settings
from django.utils.deprecation import MiddlewareMixin

api_logger = logging.getLogger("api")
performance_logger = logging.getLogger("performance")
security_logger = logging.getLogger("security")


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log all API requests and responses.

    Logs:
    - Request method, path, headers, body
    - Response status, headers, body (optional)
    - Request duration
    - User information
    - IP address
    """

    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)

    def process_request(self, request):
        """Called before view is executed"""
        # Store start time
        request._start_time = time.time()

        # Get client IP
        request._client_ip = self.get_client_ip(request)

        # Log request details
        if self.should_log_request(request):
            self.log_request(request)

        return None

    def process_response(self, request, response):
        """Called after view is executed"""
        # Calculate request duration
        if hasattr(request, "_start_time"):
            duration = time.time() - request._start_time
            request._duration = duration

            # Log response details
            if self.should_log_request(request):
                self.log_response(request, response, duration)

            # Log slow requests
            if duration > getattr(settings, "SLOW_REQUEST_THRESHOLD", 1.0):
                self.log_slow_request(request, response, duration)

        return response

    def process_exception(self, request, exception):
        """Called when view raises an exception"""
        duration = time.time() - getattr(request, "_start_time", time.time())

        api_logger.error(
            f"Exception in request: {request.method} {request.path}",
            extra={
                "method": request.method,
                "path": request.path,
                "user": str(request.user) if hasattr(request, "user") else "Anonymous",
                "ip_address": getattr(request, "_client_ip", "Unknown"),
                "duration": duration,
                "exception_type": type(exception).__name__,
                "exception_message": str(exception),
            },
            exc_info=True,
        )

        return None

    def should_log_request(self, request):
        """Determine if request should be logged"""
        # Skip static files and media
        if request.path.startswith("/static/") or request.path.startswith("/media/"):
            return False

        # Skip health check endpoints
        if request.path in ["/health/", "/ping/", "/ready/"]:
            return False

        # Only log API requests
        if request.path.startswith("/api/"):
            return True

        return False

    def log_request(self, request):
        """Log incoming request"""
        # Get request body (careful with large payloads)
        try:
            if request.body:
                body = request.body.decode("utf-8")
                # Truncate large bodies
                if len(body) > 1000:
                    body = body[:1000] + "... (truncated)"
                # Parse JSON if possible
                try:
                    body = json.loads(body)
                    # Mask sensitive fields
                    body = self.mask_sensitive_data(body)
                except:
                    pass
            else:
                body = None
        except:
            body = None

        api_logger.info(
            f"Request: {request.method} {request.path}",
            extra={
                "method": request.method,
                "path": request.path,
                "query_params": dict(request.GET),
                "body": body,
                "user": str(request.user) if hasattr(request, "user") else "Anonymous",
                "user_id": request.user.id
                if hasattr(request, "user") and request.user.is_authenticated
                else None,
                "ip_address": getattr(request, "_client_ip", "Unknown"),
                "user_agent": request.META.get("HTTP_USER_AGENT", "Unknown"),
                "content_type": request.content_type,
            },
        )

    def log_response(self, request, response, duration):
        """Log outgoing response"""
        # Get response body (optional, can be verbose)
        response_body = None
        if hasattr(response, "content") and getattr(
            settings, "LOG_RESPONSE_BODY", False
        ):
            try:
                content = response.content.decode("utf-8")
                if len(content) > 1000:
                    content = content[:1000] + "... (truncated)"
                try:
                    response_body = json.loads(content)
                except:
                    response_body = content
            except:
                pass

        log_level = logging.INFO
        if response.status_code >= 500:
            log_level = logging.ERROR
        elif response.status_code >= 400:
            log_level = logging.WARNING

        api_logger.log(
            log_level,
            f"Response: {request.method} {request.path} - {response.status_code}",
            extra={
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "duration": duration,
                "user": str(request.user) if hasattr(request, "user") else "Anonymous",
                "ip_address": getattr(request, "_client_ip", "Unknown"),
                "response_body": response_body,
            },
        )

    def log_slow_request(self, request, response, duration):
        """Log slow requests for performance monitoring"""
        performance_logger.warning(
            f"Slow request detected: {request.method} {request.path}",
            extra={
                "type": "slow_request",
                "method": request.method,
                "path": request.path,
                "duration": duration,
                "status_code": response.status_code,
                "user": str(request.user) if hasattr(request, "user") else "Anonymous",
                "ip_address": getattr(request, "_client_ip", "Unknown"),
            },
        )

    @staticmethod
    def get_client_ip(request):
        """Extract client IP from request"""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0].strip()
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip

    @staticmethod
    def mask_sensitive_data(data):
        """Mask sensitive fields in request/response data"""
        if not isinstance(data, dict):
            return data

        sensitive_fields = [
            "password",
            "token",
            "secret",
            "api_key",
            "access_token",
            "refresh_token",
            "client_secret",
            "private_key",
            "ssn",
            "credit_card",
            "cvv",
            "pin",
        ]

        masked_data = data.copy()
        for key in masked_data:
            if any(field in key.lower() for field in sensitive_fields):
                masked_data[key] = "***MASKED***"
            elif isinstance(masked_data[key], dict):
                masked_data[key] = RequestLoggingMiddleware.mask_sensitive_data(
                    masked_data[key]
                )

        return masked_data
