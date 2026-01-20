import uuid
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIRequestFactory, APITestCase, force_authenticate

from registry.models.apps import Application, ApplicationStatus
from registry.views.apps import ApplicationViewSet

User = get_user_model()

class ApplicationViewSetTests(APITestCase):

    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = User.objects.create_user(
            email="admin@example.com",
            password="password123",
            first_name="Admin",
            last_name="User",
        )

        self.application = Application.objects.create(
            app_name="Test App",
            client_secret="hash",
            status=ApplicationStatus.ACTIVE,
            created_by=self.user.id,
        )

    def test_list_applications(self):
        request = self.factory.get("/applications/")
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"get": "list"})
        response = view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

    @patch("registry.views.apps.create_application")
    def test_create_application_success(self, mock_create_application):
        mock_create_application.return_value = (
            self.application,
            "plain-client-secret",
        )

        payload = {"app_name": "New App"}
        request = self.factory.post("/applications/", payload, format="json")
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"post": "create"})
        response = view(request)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["app_name"], self.application.app_name)
        self.assertEqual(response.data["client_secret"], "plain-client-secret")
        self.assertEqual(response.data["status"], ApplicationStatus.ACTIVE)

    def test_create_application_invalid_payload(self):
        request = self.factory.post("/applications/", {}, format="json")
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"post": "create"})
        response = view(request)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_retrieve_application_success(self):
        request = self.factory.get(f"/applications/{self.application.client_id}/")
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"get": "retrieve"})
        response = view(request, client_id=self.application.client_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["app_name"], self.application.app_name)

    def test_retrieve_application_not_found(self):
        request = self.factory.get("/applications/unknown/")
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"get": "retrieve"})
        response = view(request, client_id=uuid.uuid4())

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("error", response.data)

    @patch("registry.views.apps.delete_application")
    def test_destroy_application_success(self, mock_delete_application):
        mock_delete_application.return_value = True

        request = self.factory.delete(
            f"/applications/{self.application.client_id}/"
        )
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"delete": "destroy"})
        response = view(request, client_id=self.application.client_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


    @patch("registry.views.apps.delete_application")
    def test_destroy_application_not_found(self, mock_delete_application):
        mock_delete_application.return_value = False

        request = self.factory.delete("/applications/unknown/")
        force_authenticate(request, user=self.user)

        view = ApplicationViewSet.as_view({"delete": "destroy"})
        response = view(request, client_id=uuid.uuid4())

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("error", response.data)
