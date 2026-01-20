from core.serializers.documentation import (
    APIDocumentationAccess,
    APIDocumentationAccessSerializer,
)


def create_api_access_key(data: dict):
    serializer = APIDocumentationAccessSerializer(data=data)
    if serializer.is_valid():
        serializer.save()
        return serializer.data, None
    return None, serializer.errors


def update_api_access_key(data: dict, instance: APIDocumentationAccess):
    serializer = APIDocumentationAccessSerializer(
        instance=instance, data=data, partial=True
    )

    if serializer.is_valid():
        serializer.save()
        return serializer.data, None
    return None, serializer.errors
