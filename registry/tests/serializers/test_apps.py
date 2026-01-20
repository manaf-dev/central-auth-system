import uuid

from django.test import TestCase

from registry.models.apps import Application, ApplicationStatus
from registry.serializers.apps import ApplicationSerializer


class ApplicationSerializerTests(TestCase):

    def setUp(self):
        self.app = Application.objects.create(
            app_name="Existing App",
            client_secret="hashed_secret",
            status=ApplicationStatus.ACTIVE,
            created_by=uuid.uuid4(),
        )

    # -------------------------------
    # ApplicationSerializer (create)
    # -------------------------------
    def test_create_serializer_valid(self):
        data = {"app_name": "New App"}
        serializer = ApplicationSerializer(data=data, context={"action": "create"})
        self.assertTrue(serializer.is_valid())

    def test_create_serializer_duplicate_app_name(self):
        data = {"app_name": "Existing App"}
        serializer = ApplicationSerializer(data=data, context={"action": "create"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("app_name", serializer.errors)
        self.assertEqual(
            str(serializer.errors["app_name"][0]),
            "application with this app name already exists."
        )


    # -------------------------------
    # ApplicationSerializer (create_response)
    # -------------------------------
    def test_create_response_serializer_fields(self):
        app = Application.objects.create(
            app_name="New App",
            client_secret="secret123",
            status=ApplicationStatus.ACTIVE,
            created_by=uuid.uuid4(),
        )
        serializer = ApplicationSerializer(app, context={"action": "create_response"})
        data = serializer.data
        self.assertIn("client_id", data)
        self.assertIn("client_secret", data)
        self.assertIn("app_name", data)
        self.assertIn("status", data)
        self.assertIn("created_at", data)

    # -------------------------------
    # ApplicationSerializer (list)
    # -------------------------------
    def test_list_serializer_output(self):
        serializer = ApplicationSerializer(self.app, context={"action": "list"})
        data = serializer.data
        self.assertIn("client_id", data)
        self.assertIn("app_name", data)
        self.assertIn("status", data)
        self.assertIn("created_at", data)
        self.assertEqual(data["app_name"], self.app.app_name)
        self.assertNotIn("client_secret", data)
        self.assertNotIn("is_active", data)

    # -------------------------------
    # ApplicationSerializer (detail)
    # -------------------------------
    def test_detail_serializer_output(self):
        serializer = ApplicationSerializer(self.app, context={"action": "detail"})
        data = serializer.data
        self.assertIn("id", data)
        self.assertIn("app_name", data)
        self.assertIn("client_id", data)
        self.assertIn("status", data)
        self.assertIn("is_active", data)
        self.assertIn("created_at", data)
        self.assertIn("updated_at", data)
        self.assertEqual(data["app_name"], self.app.app_name)
        self.assertEqual(data["status"], self.app.status)

    def test_detail_serializer_is_active_true(self):
        self.app.status = ApplicationStatus.ACTIVE
        self.app.save()
        serializer = ApplicationSerializer(self.app, context={"action": "detail"})
        self.assertTrue(serializer.data["is_active"])

    def test_detail_serializer_is_active_false(self):
        self.app.status = ApplicationStatus.DELETED
        self.app.save()
        serializer = ApplicationSerializer(self.app, context={"action": "detail"})
        self.assertFalse(serializer.data["is_active"])
