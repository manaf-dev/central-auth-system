from rest_framework.request import HttpRequest

from registry.models.apps import (
    Application,
    ApplicationStatus,
    UserApplication,
    UserApplicationStatus,
)
from registry.serializers.apps import ApplicationSerializer


def get_application_by_id(id, status=ApplicationStatus.ACTIVE):
    try:
        return Application.objects.get(id=id, status=status)
    except Application.DoesNotExist:
        return None


def get_application_by_client_id(client_id: str, status=ApplicationStatus.ACTIVE):
    try:
        return Application.objects.get(client_id=client_id, status=status)
    except Application.DoesNotExist:
        return None


def get_application_by_name(app_name: str, status=ApplicationStatus.ACTIVE):
    try:
        return Application.objects.get(app_name=app_name, status=status)
    except Application.DoesNotExist:
        return None


def list_applications(active_only: bool = True):
    if active_only:
        return Application.objects.filter(status=ApplicationStatus.ACTIVE)

    return Application.objects.all()


def get_application_info(
    request: HttpRequest,
    application: Application,
    many: bool = False,
):
    return ApplicationSerializer(
        application, many=many, context={"request": request}
    ).data


def list_user_applications(user: UserApplication):
    return UserApplication.objects.filter(
        user=user, status=UserApplicationStatus.ACTIVE
    )


def get_user_application(user, application, status=UserApplicationStatus.ACTIVE):
    """
    Get user-application by user and application
    """
    try:
        return UserApplication.objects.get(
            user=user, application=application, status=status
        )
    except UserApplication.DoesNotExist:
        return None


def user_app_membership(user, application, status=UserApplicationStatus.ACTIVE):
    return UserApplication.objects.filter(
        user=user, application=application, status=status
    ).exists()