"""
Role-Based Access Control (RBAC) with django-rest-access-policy

This module provides examples and documentation for using access policies
in the project.

QUICK START
-----------

1. Create an access policy class:

    from core.permissions.base import BaseAccessPolicy

    class MyAccessPolicy(BaseAccessPolicy):
        statements = [
            # Super admins can do anything
            {
                "action": "*",
                "principal": "authenticated",
                "effect": "allow",
                "condition": "is_super_admin",
            },
            # Employees can list and retrieve
            {
                "action": ["list", "retrieve"],
                "principal": "authenticated",
                "effect": "allow",
                "condition": "is_employee",
            },
            # Users can only access their own resources
            {
                "action": ["retrieve", "update"],
                "principal": "authenticated",
                "effect": "allow",
                "condition": "is_owner",
            },
        ]

2. Apply to a ViewSet:

    from core.permissions.mixins import AccessPolicyMixin

    class MyViewSet(AccessPolicyMixin, viewsets.ViewSet):
        access_policy = MyAccessPolicy

        def list(self, request):
            # Only accessible by employees and super admins
            pass

        def retrieve(self, request, pk):
            # Accessible by owner, employees, and super admins
            pass


AVAILABLE CONDITIONS
--------------------

Built-in conditions in BaseAccessPolicy:

- is_super_admin: User has SUPER_ADMIN role
- is_employee: User has EMPLOYEE or SUPER_ADMIN role
- is_standard_user: User has any role assigned
- is_authenticated: User is authenticated
- is_owner: User owns the object (checks user, owner, created_by fields)
- is_same_user: URL user_id matches current user
- has_role(role): User has specific role
- has_any_role(roles): User has any of the specified roles


POLICY STATEMENT STRUCTURE
--------------------------

Each statement in the `statements` list has the following structure:

{
    "action": str | list,      # View action(s) this applies to (* for all)
    "principal": str | list,   # "authenticated", "anonymous", "*", or specific
    "effect": "allow" | "deny",
    "condition": str | list,   # Condition method name(s) to check
    "condition_expression": list,  # Advanced: ["and", "cond1", "cond2"]
}


ADVANCED USAGE
--------------

1. Custom condition methods:

    class MyAccessPolicy(BaseAccessPolicy):
        statements = [...]

        def is_team_member(self, request, view, action) -> bool:
            obj = view.get_object()
            return request.user in obj.team.members.all()

2. Condition with arguments:

    class MyAccessPolicy(BaseAccessPolicy):
        statements = [
            {
                "action": "special_action",
                "principal": "authenticated",
                "effect": "allow",
                "condition": ["has_role:EMPLOYEE"],  # Passes EMPLOYEE as argument
            },
        ]

3. Complex condition expressions:

    {
        "action": "update",
        "principal": "authenticated",
        "effect": "allow",
        "condition_expression": ["or", "is_super_admin", ["and", "is_owner", "is_verified"]],
    }


AVAILABLE MIXINS
----------------

- AccessPolicyMixin: Use with `access_policy` attribute
- RoleRequiredMixin: Use with `required_roles` list
- SuperAdminRequiredMixin: Requires SUPER_ADMIN role
- EmployeeRequiredMixin: Requires EMPLOYEE or higher role


ROLE HIERARCHY
--------------

The project uses the following role hierarchy:

1. SUPER_ADMIN - Full system access
2. EMPLOYEE - Developer/staff access
3. STANDARD_USER - Regular user access

Higher roles typically inherit permissions from lower roles.
"""

# Example access policies for reference

from core.permissions.base import BaseAccessPolicy


class ExampleCRUDAccessPolicy(BaseAccessPolicy):
    """
    Example policy for a typical CRUD resource.

    - Super admins: full access
    - Employees: read-only access to all
    - Standard users: full access to own resources only
    """

    statements = [  # noqa: RUF012
        # Super admins have full access
        {
            "action": "*",
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_super_admin",
        },
        # Employees can view all resources
        {
            "action": ["list", "retrieve"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_employee",
        },
        # Standard users can manage their own resources
        {
            "action": ["list", "create"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_standard_user",
        },
        {
            "action": ["retrieve", "update", "partial_update", "destroy"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_owner",
        },
    ]


class ExampleReadOnlyAccessPolicy(BaseAccessPolicy):
    """
    Example policy for public read-only resources.

    - Anyone can list and retrieve
    - Only super admins can create/update/delete
    """

    statements = [  # noqa: RUF012
        # Anyone can read
        {
            "action": ["list", "retrieve"],
            "principal": "*",
            "effect": "allow",
        },
        # Only super admins can write
        {
            "action": ["create", "update", "partial_update", "destroy"],
            "principal": "authenticated",
            "effect": "allow",
            "condition": "is_super_admin",
        },
    ]
