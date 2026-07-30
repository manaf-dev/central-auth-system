"""
Access Policies for Registry/Application-related views.

This module defines permission policies for application management endpoints.
"""

from core.permissions.base import BaseAccessPolicy


class ApplicationAccessPolicy(BaseAccessPolicy):
    """
    Access policy for application management operations.

    Permissions:
    - List applications: Employees and Super Admins
    - Create application: Employees and Super Admins
    - Retrieve application: Owner, Employees, or Super Admins
    - Update application: Owner or Super Admins
    - Delete application: Owner or Super Admins
    """

    statements = [  # noqa: RUF012
        # Super admins have full access
        {
            "action": "*",
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_super_admin",
        },
        # Employees can list, create, and retrieve applications
        {
            "action": ["list", "create", "retrieve"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_employee",
        },
        # Application owners can manage their own applications
        # {
        #     "action": ["retrieve", "update", "partial_update", "destroy"],
        #     "principal": "authenticated",
        #     "effect": "allow",
        #     "condition": "is_application_owner",
        # },
    ]

    # def is_application_owner(self, request, view, action) -> bool:
    #     """Check if the user owns the application being accessed."""
    #     if not request.user or not request.user.is_authenticated:
    #         return False

    #     obj = view.get_object() if hasattr(view, 'get_object') else None
    #     if obj is None:
    #         return False

    #     # Check if user created the application
    #     return str(obj.created_by) == str(request.user.id)


# class TokenAccessPolicy(BaseAccessPolicy):
#     """
#     Access policy for token-related operations.

#     Standard users can only manage their own tokens.
#     Employees can manage tokens for applications they have access to.
#     Super Admins have full access.
#     """

#     statements = [
#         # Super admins have full access
#         {
#             "action": "*",
#             "principal": "authenticated",
#             "effect": "allow",
#             "condition": "is_super_admin",
#         },
#         # Users can manage their own tokens
#         {
#             "action": ["list", "create", "retrieve", "revoke"],
#             "principal": "authenticated",
#             "effect": "allow",
#             "condition": "is_token_owner",
#         },
#     ]

#     def is_token_owner(self, request, view, action) -> bool:
#         """Check if the user owns the token."""
#         if not request.user or not request.user.is_authenticated:
#             return False

#         obj = view.get_object() if hasattr(view, 'get_object') else None
#         if obj is None:
#             # For list/create actions, allow authenticated users
#             return action in ['list', 'create']

#         return str(getattr(obj, 'user_id', None)) == str(request.user.id)
