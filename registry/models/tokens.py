import secrets
import uuid
from datetime import timedelta

from django.db import models
from django.utils import timezone

from registry.models.apps import Application


class AccessToken(models.Model):
    """Access Token model"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    token = models.CharField(max_length=255, unique=True, db_index=True)
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="access_tokens"
    )
    expires_at = models.DateTimeField()
    revoked = models.BooleanField(default=False)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)

    # Link to refresh token
    refresh_token = models.ForeignKey(
        "RefreshToken",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="access_tokens",
    )

    class Meta:
        ordering = ["-created_at"]  # noqa: RUF012

    def __str__(self):
        return f"Access token for {self.application.name}"

    def is_expired(self):
        """Check if token is expired"""
        return timezone.now() > self.expires_at

    def revoke(self):
        """Revoke this token"""
        self.revoked = True
        self.revoked_at = timezone.now()
        self.save(update_fields=["revoked", "revoked_at"])

    @staticmethod
    def generate_token():
        """Generate secure access token"""
        return secrets.token_urlsafe(64)

    @classmethod
    def create_token(cls, application, expires_in_hours=1, refresh_token=None):
        """
        Create a new access token for an application.

        Args:
            application: Application instance
            expires_in_hours: Token expiration time in hours (default 1 hour)
            refresh_token: Optional RefreshToken instance to link

        Returns:
            AccessToken instance
        """
        token = cls.generate_token()
        expires_at = timezone.now() + timedelta(hours=expires_in_hours)

        return cls.objects.create(
            token=token,
            application=application,
            expires_at=expires_at,
            refresh_token=refresh_token,
        )


class RefreshToken(models.Model):
    """
    Refresh Token model for token refresh flow.

    Refresh tokens have longer expiration times and can be used
    to obtain new access tokens without re-authentication.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    token = models.CharField(max_length=255, unique=True, db_index=True)
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="refresh_tokens"
    )
    expires_at = models.DateTimeField()
    revoked = models.BooleanField(default=False)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]  # noqa: RUF012

    def __str__(self):
        return f"{self.application.name} - Refresh Token"

    def is_expired(self):
        """Check if refresh token is expired"""
        return timezone.now() > self.expires_at

    def revoke(self):
        """Revoke this refresh token"""
        self.revoked = True
        self.revoked_at = timezone.now()
        self.save(update_fields=["revoked", "revoked_at"])

    @staticmethod
    def generate_token():
        """Generate secure refresh token"""
        return secrets.token_urlsafe(64)

    @classmethod
    def create_token(cls, application, expires_in_days=90):
        """
        Create a new refresh token for an application.

        Args:
            application: Application instance
            expires_in_days: Token expiration time in days (default 90 days)

        Returns:
            RefreshToken instance
        """
        token = cls.generate_token()
        expires_at = timezone.now() + timedelta(days=expires_in_days)

        return cls.objects.create(
            token=token,
            application=application,
            expires_at=expires_at,
        )

    def rotate(self):
        """
        Rotate refresh token (create new, revoke old).

        Returns:
            New RefreshToken instance
        """
        # Create new refresh token with same family
        new_token = RefreshToken.create_token(
            application=self.application,
        )

        # Revoke current token
        self.revoke()

        return new_token
