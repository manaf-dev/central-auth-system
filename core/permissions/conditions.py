"""
Standalone condition functions for use with django-rest-access-policy.

These functions can be used in policy statements or imported for custom checks.
"""

from users.models.accounts import UserRole


def is_super_admin(request) -> bool:
    """Check if the user has SUPER_ADMIN role."""
    if not request.user or not request.user.is_authenticated:
        return False
    return request.user.role_assignments.filter(role=UserRole.SUPER_ADMIN).exists()


def is_employee(request) -> bool:
    """Check if the user has EMPLOYEE role (or higher)."""
    if not request.user or not request.user.is_authenticated:
        return False
    employee_roles = [UserRole.EMPLOYEE, UserRole.SUPER_ADMIN]
    return request.user.role_assignments.filter(role__in=employee_roles).exists()


def is_standard_user(request) -> bool:
    """Check if the user is a standard user (any authenticated user with a role)."""
    if not request.user or not request.user.is_authenticated:
        return False
    return request.user.role_assignments.exists()


def is_owner(request, obj, field_name: str | None = None) -> bool:
    """
    Check if the user is the owner of the given object.

    Args:
        request: The HTTP request
        obj: The object to check ownership of
        field_name: Optional specific field to check for owner
    """
    if not request.user or not request.user.is_authenticated:
        return False

    if obj is None:
        return False

    if field_name:
        if hasattr(obj, field_name):
            owner = getattr(obj, field_name)
            return owner == request.user or owner == request.user.id
        return False

    # Check common owner field names
    owner_fields = ["user", "owner", "created_by", "user_id"]
    for field in owner_fields:
        if hasattr(obj, field):
            owner = getattr(obj, field)
            if owner == request.user or owner == request.user.id:
                return True

    return False


def has_role(request, role: str) -> bool:
    """
    Check if the user has a specific role.

    Args:
        request: The HTTP request
        role: The role to check for
    """
    if not request.user or not request.user.is_authenticated:
        return False
    return request.user.role_assignments.filter(role=role).exists()


def has_any_role(request, roles: list) -> bool:
    """
    Check if the user has any of the specified roles.

    Args:
        request: The HTTP request
        roles: List of roles to check for
    """
    if not request.user or not request.user.is_authenticated:
        return False
    return request.user.role_assignments.filter(role__in=roles).exists()
