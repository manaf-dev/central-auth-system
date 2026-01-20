import uuid
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from registry.models.apps import Application, ApplicationStatus
from registry.services.apps import (
    authenticate_application,
    create_application,
    delete_application,
)

User = get_user_model()


class ApplicationServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com", password="password"
        )
        self.created_by_user = self.user.id

        self.application = Application.objects.create(
            app_name="Existing App",
            client_secret="existing_secret",
            status=ApplicationStatus.ACTIVE,
            created_by=self.created_by_user,
        )

    def test_create_application_success(self):
        app_name = "New App"
        application, client_secret = create_application(
            app_name=app_name,
            created_by=self.created_by_user,
        )

        self.assertEqual(application.app_name, app_name)
        self.assertEqual(application.status, ApplicationStatus.ACTIVE)
        self.assertIsNotNone(application.client_secret)
        self.assertEqual(client_secret, application.client_secret)
        self.assertTrue(Application.objects.filter(app_name=app_name).exists())

    @patch("registry.services.apps.Application.objects.create")
    def test_create_application_is_atomic(self, mock_create):
        mock_create.side_effect = IntegrityError("DB failure")

        with self.assertRaises(IntegrityError):
            create_application(
                app_name="Atomic App",
                created_by=self.created_by_user,
            )

        self.assertFalse(Application.objects.filter(app_name="Atomic App").exists())

    def test_delete_application_success(self):
        result = delete_application(self.application.client_id)
        self.application.refresh_from_db()

        self.assertTrue(result)
        self.assertEqual(self.application.status, ApplicationStatus.DELETED)

    def test_delete_application_returns_false_if_not_found(self):
        result = delete_application(uuid.uuid4())
        self.assertFalse(result)

    def test_authenticate_application_success(self):
        is_valid, app, _ = authenticate_application(
            client_id=self.application.client_id,
            client_secret=self.application.client_secret,
        )
        self.assertTrue(is_valid)
        self.assertEqual(app, self.application)

    def test_authenticate_application_invalid_secret(self):
        is_valid, app, _ = authenticate_application(
            client_id=self.application.client_id,
            client_secret="wrong-secret",
        )
        self.assertFalse(is_valid)
        self.assertIsNone(app)

    def test_authenticate_application_application_not_found(self):
        is_valid, app, _ = authenticate_application(
            client_id=uuid.uuid4(),
            client_secret="any-secret",
        )
        self.assertFalse(is_valid)
        self.assertIsNone(app)

    def test_authenticate_application_deleted_application(self):
        self.application.status = ApplicationStatus.DELETED
        self.application.save()

        is_valid, app, _ = authenticate_application(
            client_id=self.application.client_id,
            client_secret="any-secret",
        )
        self.assertFalse(is_valid)
        self.assertIsNone(app)
