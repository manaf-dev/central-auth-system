from django.core.exceptions import ValidationError
from django.http import HttpRequest

from core.models.documentation import APIDocumentationAccess
from core.serializers.documentation import APIDocumentationAccessSerializer


def get_api_accessors():
    return APIDocumentationAccess.objects.all()


def get_api_accessor_by_email(email: str):
    try:
        accessor = APIDocumentationAccess.objects.get(email=email)
    except (APIDocumentationAccess.DoesNotExist, ValidationError, ValueError):
        return None
    else:
        return accessor


def api_accessor_info(
    accessor: APIDocumentationAccess,
    request: HttpRequest,
    many: bool = False,
):
    return APIDocumentationAccessSerializer(
        accessor, context={"request": request}, many=many
    ).data
