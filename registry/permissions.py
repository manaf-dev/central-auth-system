from rest_framework.permissions import BasePermission

from registry.models.apps import ApplicationStatus

from .selectors.apps import get_application_by_client_id


class IsAuthenticatedApplication(BasePermission):
    """
    Permission class that allows access only to authenticated applications.

    This is similar to IsAuthenticated but works with Application objects
    instead of User objects.
    """

    message = "Authentication credentials were not provided or are invalid."

    def has_permission(self, request, view):
        """
        Check if the request is authenticated with a valid application.
        """
        # Check if the request has an app_client_id
        app_client_id = getattr(request, "app_client_id", None)
        if not app_client_id:
            return False

        application = get_application_by_client_id(app_client_id)
        if not application:
            return False

        if application.status != ApplicationStatus.ACTIVE:
            return False

        return True
