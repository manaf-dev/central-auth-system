from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from users.models.accounts import (
    UserRole,
    UserRoleAssignment,
    UserStatus,
)

UserAccount = get_user_model()


class UserAccountModelTest(TestCase):
    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="user@example.com",
            password="password123",
            first_name="John",
            last_name="Doe",
        )

    def test_user_creation(self):
        """UserAccount instance is created successfully"""
        self.assertEqual(UserAccount.objects.count(), 1)

    def test_user_email_normalized(self):
        """Email is normalized during creation"""
        self.assertEqual(self.user.email, "user@example.com")

    def test_default_user_status(self):
        """Default user status is PENDING_VERIFICATION"""
        self.assertEqual(self.user.status, UserStatus.PENDING_VERIFICATION)

    def test_email_verified_default(self):
        """email_verified defaults to False"""
        self.assertFalse(self.user.email_verified)

    def test_user_is_active_by_default(self):
        """User is active by default"""
        self.assertTrue(self.user.is_active)

    def test_string_representation(self):
        """__str__ returns correct value"""
        expected = "user@example.com (John Doe)"
        self.assertEqual(str(self.user), expected)

    def test_has_perm_returns_true(self):
        """has_perm always returns True"""
        self.assertTrue(self.user.has_perm("any_permission"))

    def test_has_module_perms_returns_true(self):
        """has_module_perms always returns True"""
        self.assertTrue(self.user.has_module_perms("any_app"))


class UserAccountManagerTest(TestCase):
    def test_create_user_without_email_raises_error(self):
        """Creating user without email raises ValueError"""
        with self.assertRaises(ValueError):
            UserAccount.objects.create_user(
                email="",
                password="password123",
            )

    def test_create_superuser(self):
        """Superuser is created with correct attributes and role"""
        admin = UserAccount.objects.create_superuser(
            email="admin@example.com",
            password="adminpass",
            first_name="Admin",
            last_name="User",
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.email_verified)
        self.assertEqual(admin.status, UserStatus.ACTIVE)

        roles = admin.role_assignments.values_list("role", flat=True)
        self.assertIn(UserRole.SUPER_ADMIN, roles)


class UserRoleAssignmentModelTest(TestCase):
    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="roleuser@example.com",
            password="password123",
            first_name="Role",
            last_name="User",
        )

        self.assignment = UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.STANDARD_USER,
        )

    def test_role_assignment_creation(self):
        """UserRoleAssignment instance is created successfully"""
        self.assertEqual(UserRoleAssignment.objects.count(), 1)

    def test_role_assignment_fields(self):
        """Role assignment fields are stored correctly"""
        self.assertEqual(self.assignment.user, self.user)
        self.assertEqual(self.assignment.role, UserRole.STANDARD_USER)
        self.assertIsNotNone(self.assignment.assigned_at)

    def test_string_representation(self):
        """__str__ returns correct value"""
        expected = "roleuser@example.com - STANDARD_USER"
        self.assertEqual(str(self.assignment), expected)


class UserAccountAdditionalTests(TestCase):
    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="employee@example.com",
            password="password123",
            first_name="Jane",
            last_name="Smith",
        )

    def test_user_can_have_multiple_roles(self):
        """User can be assigned multiple roles"""
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.STANDARD_USER,
        )
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.EMPLOYEE,
        )

        self.assertEqual(self.user.role_assignments.count(), 2)

    def test_unique_user_role_constraint(self):
        """Same role cannot be assigned twice to same user"""
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.EMPLOYEE,
        )

        with self.assertRaises(Exception):  # noqa: B017
            UserRoleAssignment.objects.create(
                user=self.user,
                role=UserRole.EMPLOYEE,
            )

    def test_is_employee_returns_false_without_employee_role(self):
        """is_employee returns False for standard users"""
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.STANDARD_USER,
        )
        self.assertFalse(self.user.is_employee())

    def test_is_employee_returns_true_for_employee(self):
        """is_employee returns True for EMPLOYEE role"""
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.EMPLOYEE,
        )
        self.assertTrue(self.user.is_employee())

    def test_is_employee_returns_true_for_super_admin(self):
        """is_employee returns True for SUPER_ADMIN role"""
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.SUPER_ADMIN,
        )
        self.assertTrue(self.user.is_employee())

    def test_get_roles_returns_list_of_roles(self):
        """get_roles returns list of role names"""
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.STANDARD_USER,
        )
        UserRoleAssignment.objects.create(
            user=self.user,
            role=UserRole.EMPLOYEE,
        )

        roles = self.user.get_roles()
        self.assertIn(UserRole.STANDARD_USER, roles)
        self.assertIn(UserRole.EMPLOYEE, roles)

    def test_soft_delete_fields(self):
        """Soft delete fields can be set correctly"""
        self.user.is_deleted = True
        self.user.deleted_at = timezone.now()
        self.user.save()

        self.user.refresh_from_db()
        self.assertTrue(self.user.is_deleted)
        self.assertIsNotNone(self.user.deleted_at)
