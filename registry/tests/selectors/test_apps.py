import uuid

from django.test import TestCase, RequestFactory

from registry.models.apps import Application, ApplicationStatus
from registry.selectors.apps import (
    get_application_by_id,
    get_application_by_client_id,
    get_application_by_name,
    list_applications,
    get_application_info,
)


class ApplicationSelectorsTest(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.active_app = Application.objects.create(
            app_name="Active App",
            client_secret="active_hash",
            status=ApplicationStatus.ACTIVE,
            created_by=uuid.uuid4(),
        )

        self.inactive_app = Application.objects.create(
            app_name="Inactive App",
            client_secret="inactive_hash",
            status=ApplicationStatus.SUSPENDED,
            created_by=uuid.uuid4(),
        )

    def test_get_application_by_id_success(self):
        app = get_application_by_id(self.active_app.id)
        self.assertEqual(app, self.active_app)

    def test_get_application_by_id_returns_none_for_wrong_status(self):
        app = get_application_by_id(self.inactive_app.id)
        self.assertIsNone(app)

    def test_get_application_by_id_with_custom_status(self):
        self.inactive_app.status = ApplicationStatus.SUSPENDED
        self.inactive_app.save()

        app = get_application_by_id(
            self.inactive_app.id,
            status=ApplicationStatus.SUSPENDED,
        )
        self.assertEqual(app, self.inactive_app)

    def test_get_application_by_client_id_success(self):
        app = get_application_by_client_id(self.active_app.client_id)
        self.assertEqual(app, self.active_app)

    def test_get_application_by_client_id_returns_none(self):
        app = get_application_by_client_id(uuid.uuid4())
        self.assertIsNone(app)

    def test_get_application_by_name_success(self):
        app = get_application_by_name("Active App")
        self.assertEqual(app, self.active_app)

    def test_get_application_by_name_returns_none(self):
        app = get_application_by_name("Nonexistent App")
        self.assertIsNone(app)

    def test_get_application_by_name_case_sensitive(self):
        app = get_application_by_name("active app")
        self.assertIsNone(app)

    def test_list_applications_active_only_default(self):
        apps = list_applications()
        self.assertEqual(apps.count(), 1)
        self.assertIn(self.active_app, apps)

    def test_list_applications_all(self):
        apps = list_applications(active_only=False)
        self.assertEqual(apps.count(), 2)

    def test_list_applications_returns_queryset(self):
        apps = list_applications()
        self.assertTrue(hasattr(apps, "filter"))

    def test_get_application_info_single(self):
        request = self.factory.get("/test/")
        data = get_application_info(request, self.active_app)

        self.assertIsInstance(data, dict)
        self.assertEqual(data["app_name"], self.active_app.app_name)
        self.assertEqual(str(data["id"]), str(self.active_app.id))

    def test_get_application_info_many(self):
        request = self.factory.get("/test/")
        data = get_application_info(
            request,
            [self.active_app],
            many=True,
        )

        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["app_name"], self.active_app.app_name)
