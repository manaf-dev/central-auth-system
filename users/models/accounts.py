import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from phonenumber_field.modelfields import PhoneNumberField


class UserRole(models.TextChoices):
    STANDARD_USER = "STANDARD_USER", "Standard User"
    EMPLOYEE = "EMPLOYEE", "Employee"
    SUPER_ADMIN = "SUPER_ADMIN", "Super Administrator"


class UserStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    SUSPENDED = "SUSPENDED", "Suspended"
    DELETED = "DELETED", "Deleted"
    PENDING_VERIFICATION = "PENDING_VERIFICATION", "Pending Email Verification"


class UserAccountManager(BaseUserManager):
    def create_user(self, email, password=None, **kwargs):
        """
        Creates and saves a User with the given email, date of
        birth and password.
        """
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **kwargs)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **kwargs):
        """
        Creates and saves a superuser with the given email, date of
        birth and password.
        """
        user = self.create_user(email=email, password=password, **kwargs)
        user.is_staff = True
        user.is_superuser = True
        user.status = UserStatus.ACTIVE
        user.email_verified = True
        user.save(using=self._db)
        UserRoleAssignment.objects.get_or_create(user=user, role=UserRole.SUPER_ADMIN)

        return user


class UserAccount(AbstractBaseUser):
    """This is the user account for cas system."""

    id = models.UUIDField(editable=False, unique=True, primary_key=True, default=uuid.uuid4)

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    other_names = models.CharField(max_length=100, blank=True, null=True)
    phone_number = PhoneNumberField(blank=True, null=True, region=None)
    profile_picture = models.ImageField(
        upload_to="profile_pictures/", blank=True, null=True
    )
    email_verified = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=UserStatus.choices,
        default=UserStatus.PENDING_VERIFICATION,
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    date_joined = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(blank=True, null=True)

    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(blank=True, null=True)

    objects = UserAccountManager()
    USERNAME_FIELD = "email"

    def __str__(self):
        return self.email

    def has_role(self, role: str) -> bool:
        """Check if user has a specific role."""
        return self.role_assignments.filter(role=role).exists()

    def get_roles(self):
        """Get list of role names for this user."""
        return list(self.role_assignments.values_list("role", flat=True))

    def has_perm(self, perm, obj=None):
        return True

    def has_module_perms(self, app_label):
        return True


class UserRoleAssignment(models.Model):
    """
    Maps users to roles.
    Users can have multiple roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        UserAccount, on_delete=models.CASCADE, related_name="role_assignments"
    )
    role = models.CharField(max_length=30, choices=UserRole.choices)

    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.UUIDField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "role"],
                name="unique_user_role",
            )
        ]

