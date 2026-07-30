# authentication/models.py
import uuid

from django.db import models


class RefreshToken(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user_id = models.UUIDField(db_index=True)
    app_client_id = models.CharField(max_length=80, db_index=True)

    token_hash = models.CharField(max_length=64, unique=True)  # sha256 hex
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    revoked = models.BooleanField(default=False)
    revoked_at = models.DateTimeField(null=True, blank=True)

    # rotation / reuse detection
    replaced_by_hash = models.CharField(max_length=64, null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]  # noqa: RUF012
