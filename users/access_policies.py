"""
Access Policies for User-related views.

This module defines permission policies for user management endpoints.
"""

from core.permissions.base import BaseAccessPolicy


class UserAccessPolicy(BaseAccessPolicy):
    """
    Access policy for user management operations.

    Permissions:
    - List users: Employees and Super Admins only
    - Retrieve user: Owner, Employees, or Super Admins
    - Create user: Super Admins only (regular signup uses different endpoint)
    - Update user: Owner or Super Admins
    - Delete user: Super Admins only
    """

    statements = [  # noqa: RUF012
        # Allow super admins full access
        {
            "action": "*",
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_super_admin",
        },
        # Allow employees to list and retrieve users
        {
            "action": ["list", "list_users", "retrieve"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_employee",
        },
        # Allow users to retrieve and update their own profile
        # {
        #     "action": ["retrieve", "retrieve_account", "update", "partial_update"],
        #     "principal": "authenticated",
        #     "effect": "allow",
        #     "condition": "is_same_user",
        # },
        # Allow authenticated users to view their own profile
        # {
        #     "action": ["me", "profile"],
        #     "principal": "authenticated",
        #     "effect": "allow",
        # },
    ]


class UserRoleAssignmentAccessPolicy(BaseAccessPolicy):
    """
    Access policy for user role assignment operations.

    Only Super Admins can assign or remove roles.
    """

    statements = [  # noqa: RUF012
        {
            "action": "*",
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_super_admin",
        },
    ]


class UserProfileAccessPolicy(BaseAccessPolicy):
    """
    Access policy for user profile operations.

    Users can only access and modify their own profile.
    Super Admins can access any profile.
    """

    statements = [  # noqa: RUF012
        # Super admins have full access
        {
            "action": "*",
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_super_admin",
        },
        # Users can view and update their own profile
        {
            "action": ["retrieve", "update", "partial_update"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_owner",
        },
    ]
