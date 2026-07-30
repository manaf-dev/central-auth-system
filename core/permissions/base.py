"""
Base Access Policy for django-rest-access-policy integration.

This module provides a base class for all access policies in the application,
integrating with the UserRole and UserRoleAssignment models.
"""

from rest_access_policy import AccessPolicy

from users.models.accounts import UserRole


class BaseAccessPolicy(AccessPolicy):
    """
    Base Access Policy that provides common condition methods
    for role-based access control.

    All access policies should inherit from this class.
    """

    # Define role hierarchy (higher roles include permissions of lower roles)
    ROLE_HIERARCHY = {  # noqa: RUF012
        UserRole.SUPER_ADMIN: [
            UserRole.SUPER_ADMIN,
            UserRole.EMPLOYEE,
            UserRole.STANDARD_USER,
        ],
        UserRole.EMPLOYEE: [UserRole.EMPLOYEE, UserRole.STANDARD_USER],
        UserRole.STANDARD_USER: [UserRole.STANDARD_USER],
    }

    def is_super_admin(self, request, view, action) -> bool:
        """Check if the user has SUPER_ADMIN role."""
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.role_assignments.filter(role=UserRole.SUPER_ADMIN).exists()

    def is_employee(self, request, view, action) -> bool:
        """Check if the user has EMPLOYEE role (or higher)."""
        if not request.user or not request.user.is_authenticated:
            return False
        employee_roles = [UserRole.EMPLOYEE, UserRole.SUPER_ADMIN]
        return request.user.role_assignments.filter(role__in=employee_roles).exists()

    def is_standard_user(self, request, view, action) -> bool:
        """Check if the user is a standard user (or higher)."""
        if not request.user or not request.user.is_authenticated:
            return False
        # All authenticated users with any role are at least standard users
        return request.user.role_assignments.exists()

    def has_role(self, request, view, action, role: str) -> bool:
        """
        Check if the user has a specific role.

        Args:
            role: The role to check for (e.g., 'SUPER_ADMIN', 'EMPLOYEE', 'STANDARD_USER')
        """
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.role_assignments.filter(role=role).exists()

    def has_any_role(self, request, view, action, roles: list) -> bool:
        """
        Check if the user has any of the specified roles.

        Args:
            roles: List of roles to check for
        """
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.role_assignments.filter(role__in=roles).exists()

    def is_owner(self, request, view, action) -> bool:
        """
        Check if the user is the owner of the object being accessed.

        This method looks for common owner fields on the object:
        - user
        - owner
        - created_by

        Override this method in subclasses for custom ownership logic.
        """
        if not request.user or not request.user.is_authenticated:
            return False

        obj = view.get_object() if hasattr(view, "get_object") else None
        if obj is None:
            return False

        # Check common owner field names
        owner_fields = ["user", "owner", "created_by", "user_id"]
        for field in owner_fields:
            if hasattr(obj, field):
                owner = getattr(obj, field)
                if owner == request.user or owner == request.user.id:
                    return True

        return False

    def is_owner_by_field(self, request, view, action, field_name: str) -> bool:
        """
        Check if the user owns the object by a specific field.

        Args:
            field_name: The field name on the object that contains the owner
        """
        if not request.user or not request.user.is_authenticated:
            return False

        obj = view.get_object() if hasattr(view, "get_object") else None
        if obj is None:
            return False

        if hasattr(obj, field_name):
            owner = getattr(obj, field_name)
            return owner == request.user or owner == request.user.id

        return False

    def is_authenticated(self, request, view, action) -> bool:
        """Check if the user is authenticated."""
        return request.user and request.user.is_authenticated

    def is_same_user(self, request, view, action) -> bool:
        """
        Check if the user is accessing their own resource.

        Looks for user_id or pk in URL kwargs that matches the current user.
        """
        if not request.user or not request.user.is_authenticated:
            return False

        # Check various URL parameter names
        user_identifiers = ["user_id", "pk", "id"]
        for identifier in user_identifiers:
            if identifier in view.kwargs:
                target_id = view.kwargs[identifier]
                if str(request.user.id) == str(target_id):
                    return True

        return False
