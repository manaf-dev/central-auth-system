from unittest.mock import patch

from django.test import TestCase

from core.utils.exceptions import UnprocessableEntityException
from users.models.accounts import UserAccount, UserRole, UserRoleAssignment
from users.services.accounts import add_role_to_user, create_user_account


class UserAccountServiceTests(TestCase):
    def setUp(self):
        self.email = "newuser@example.com"
        self.password = "password123"

    # -------------------------------
    # add_role_to_user
    # -------------------------------
    def test_add_role_to_user_assigns_role(self):
        user = UserAccount.objects.create_user(email=self.email, password=self.password)

        user = add_role_to_user(user, UserRole.STANDARD_USER)
        assignment = UserRoleAssignment.objects.get(
            user=user, role=UserRole.STANDARD_USER
        )
        self.assertEqual(assignment.role, UserRole.STANDARD_USER)

    # -------------------------------
    # create_user_account
    # -------------------------------
    @patch("users.services.accounts.create_verification_token")
    @patch("users.services.accounts.generate_otp")
    def test_create_user_account_success_standard_user(
        self, mock_generate_otp, mock_create_token
    ):
        mock_generate_otp.return_value = "123456"
        mock_create_token.return_value = True

        user, otp = create_user_account(
            email=self.email,
            password=self.password,
            first_name="John",
            last_name="Doe",
        )

        self.assertIsInstance(user, UserAccount)
        self.assertEqual(user.email, self.email)
        self.assertEqual(otp, "123456")

        # Check role assignment
        assignment = UserRoleAssignment.objects.get(user=user)
        self.assertEqual(assignment.role, UserRole.STANDARD_USER)

    @patch("users.services.accounts.create_verification_token")
    @patch("users.services.accounts.generate_otp")
    def test_create_user_account_success_staff_user(
        self, mock_generate_otp, mock_create_token
    ):
        mock_generate_otp.return_value = "654321"
        mock_create_token.return_value = True

        user, otp = create_user_account(
            email=self.email,
            password=self.password,
            first_name="Alice",
            last_name="Smith",
            is_staff=True,
        )

        self.assertIsInstance(user, UserAccount)
        self.assertEqual(user.email, self.email)
        self.assertEqual(otp, "654321")

        # Staff should get EMPLOYEE role
        assignment = UserRoleAssignment.objects.get(user=user)
        self.assertEqual(assignment.role, UserRole.EMPLOYEE)

    @patch("users.services.accounts.create_verification_token")
    @patch("users.services.accounts.generate_otp")
    def test_create_user_account_token_creation_failure(
        self, mock_generate_otp, mock_create_token
    ):
        mock_generate_otp.return_value = "000000"
        mock_create_token.return_value = False  # Simulate failure

        with self.assertRaises(UnprocessableEntityException) as context:
            create_user_account(
                email=self.email,
                password=self.password,
                first_name="Fail",
                last_name="User",
            )

        self.assertIn("Failed to create user account", str(context.exception))

    @patch("users.services.accounts.create_verification_token")
    @patch("users.services.accounts.generate_otp")
    def test_create_user_account_exception_handling(
        self, mock_generate_otp, mock_create_token
    ):
        mock_generate_otp.side_effect = Exception("Unexpected error")
        mock_create_token.return_value = True

        with self.assertRaises(UnprocessableEntityException) as context:
            create_user_account(
                email=self.email,
                password=self.password,
                first_name="Error",
                last_name="Case",
            )

        self.assertIn("Account creation failed", str(context.exception))
        self.assertIn("Unexpected error", str(context.exception))
