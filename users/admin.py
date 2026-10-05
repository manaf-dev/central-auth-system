from django.contrib import admin

from users.models.accounts import UserAccount, UserRoleAssignment
from users.models.verification import PasswordResetToken, VerificationToken

# Register your models here.
admin.site.register(VerificationToken)
admin.site.register(PasswordResetToken)
admin.site.register(UserRoleAssignment)


class UserRoleAssignmentInline(admin.TabularInline):
    model = UserRoleAssignment
    extra = 0
    fields = ("role", "assigned_at", "assigned_by")
    readonly_fields = ("assigned_at",)


@admin.register(UserAccount)
class UserAccountAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "first_name",
        "last_name",
        "status",
        "email_verified",
        "is_active",
        "is_staff",
    )

    search_fields = ("email", "first_name", "last_name")
    list_filter = ("status", "email_verified", "is_staff")

    inlines = [UserRoleAssignmentInline]  # noqa: RUF012
