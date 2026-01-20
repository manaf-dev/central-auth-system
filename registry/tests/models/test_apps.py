import uuid
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from registry.models.apps import (
    Application,
    ApplicationStatus,
    UserApplication,
    USER_APPLICATION_STATUS,
)
import uuid
UserAccount = get_user_model()


class ApplicationModelTest(TestCase):

    def setUp(self):
        self.application = Application.objects.create(
            app_name="Test App",
            client_secret="hashed_secret_value",
            created_by=uuid.uuid4(),
        )

    def test_application_creation(self):
        """Application instance is created successfully"""
        self.assertEqual(Application.objects.count(), 1)

    def test_application_fields(self):
        """Application fields store correct values"""
        self.assertEqual(self.application.app_name, "Test App")
        self.assertIsNotNone(self.application.client_id)
        self.assertEqual(
            self.application.status, ApplicationStatus.PENDING_APPROVAL
        )

    def test_default_application_status(self):
        """Default application status is PENDING_APPROVAL"""
        self.assertEqual(
            self.application.status, ApplicationStatus.PENDING_APPROVAL
        )

    def test_application_ordering(self):
        """Applications are ordered by created_at descending"""
        app2 = Application.objects.create(
            app_name="Another App",
            client_secret="another_hash",
            created_by=uuid.uuid4(),
        )
        apps = Application.objects.all()
        self.assertEqual(apps.first(), app2)

    def test_string_representation(self):
        """__str__ returns correct value"""
        expected = f"{self.application.app_name} ({self.application.client_id})"
        self.assertEqual(str(self.application), expected)

    def test_is_active_property_false(self):
        """is_active returns False when application is not ACTIVE"""
        self.assertFalse(self.application.is_active)

    def test_is_active_property_true(self):
        """is_active returns True when application is ACTIVE"""
        self.application.status = ApplicationStatus.ACTIVE
        self.application.save()
        self.assertTrue(self.application.is_active)


class UserApplicationModelTest(TestCase):

    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="appuser@example.com",
            password="password123",
            first_name="App",
            last_name="User",
        )

        self.application = Application.objects.create(
            app_name="User App",
            client_secret="user_app_hash",
            created_by=uuid.uuid4(),
        )

        self.user_application = UserApplication.objects.create(
            user=self.user,
            application=self.application,
        )

    def test_user_application_creation(self):
        """UserApplication instance is created successfully"""
        self.assertEqual(UserApplication.objects.count(), 1)

    def test_user_application_fields(self):
        """UserApplication fields store correct values"""
        self.assertEqual(self.user_application.user, self.user)
        self.assertEqual(self.user_application.application, self.application)
        self.assertEqual(
            self.user_application.status, USER_APPLICATION_STATUS.ACTIVE
        )

    def test_string_representation(self):
        """__str__ returns correct value"""
        expected = f"{self.user.email} - {self.application.app_name}"
        self.assertEqual(str(self.user_application), expected)


class ApplicationAdditionalTests(TestCase):

    def setUp(self):
        self.application = Application.objects.create(
            app_name="Secure App",
            client_secret="secure_hash",
            created_by=uuid.uuid4(),
        )

    def test_application_status_transitions(self):
        """Application status can be updated"""
        self.application.status = ApplicationStatus.ACTIVE
        self.application.save()
        self.assertEqual(self.application.status, ApplicationStatus.ACTIVE)

    def test_client_id_is_immutable(self):
        """client_id should not change once created"""
        original_client_id = self.application.client_id
        self.application.save()
        self.application.refresh_from_db()
        self.assertEqual(self.application.client_id, original_client_id)


class UserApplicationAdditionalTests(TestCase):

    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email="ua@example.com",
            password="password123",
            first_name="UA",
            last_name="Tester",
        )

        self.application = Application.objects.create(
            app_name="Bound App",
            client_secret="bound_hash",
            created_by=uuid.uuid4(),
        )

    def test_unique_user_application_constraint(self):
        """User cannot be assigned same application twice"""
        UserApplication.objects.create(
            user=self.user,
            application=self.application,
        )

        with self.assertRaises(Exception):
            UserApplication.objects.create(
                user=self.user,
                application=self.application,
            )

    def test_user_application_status_update(self):
        """UserApplication status can be updated"""
        ua = UserApplication.objects.create(
            user=self.user,
            application=self.application,
        )
        ua.status = USER_APPLICATION_STATUS.SUSPENDED
        ua.save()

        ua.refresh_from_db()
        self.assertEqual(ua.status, USER_APPLICATION_STATUS.SUSPENDED)

    def test_user_application_cascade_delete_user(self):
        """Deleting user deletes related UserApplication"""
        ua = UserApplication.objects.create(
            user=self.user,
            application=self.application,
        )
        self.user.delete()
        self.assertEqual(UserApplication.objects.count(), 0)

    def test_user_application_cascade_delete_application(self):
        """Deleting application deletes related UserApplication"""
        ua = UserApplication.objects.create(
            user=self.user,
            application=self.application,
        )
        self.application.delete()
        self.assertEqual(UserApplication.objects.count(), 0)
