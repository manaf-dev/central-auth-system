import uuid

from django.db import models

from users.models.accounts import UserAccount


class ApplicationStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    DISABLED = "DISABLED", "Disabled"


class UserApplicationStatus(models.TextChoices):
    PENDING_APPROVAL = "PENDING_APPROVAL", "Pending Approval"
    ACTIVE = "ACTIVE", "Active"
    DELETED = "DELETED", "Deleted"
    REVOKED = "REVOKED", "Revoked"


class Application(models.Model):
    """
    Application model to register applications
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    client_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    client_secret_hash = models.CharField(max_length=255, unique=True, editable=False)
    status = models.CharField(
        max_length=20,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField()

    class Meta:
        ordering = ["-created_at"]  # noqa: RUF012

    def __str__(self):
        return self.name


class UserApplication(models.Model):
    """
    Relationship between CAS user and an application.
    This is how "delete from app A but not others" works.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(UserAccount, on_delete=models.CASCADE)
    application = models.ForeignKey(Application, on_delete=models.CASCADE)
    status = models.CharField(
        choices=UserApplicationStatus.choices,
        default=UserApplicationStatus.PENDING_APPROVAL,
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.email} - {self.application.name}"

    class Meta:
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["user", "application"], name="unique_user_application"
            )
        ]
