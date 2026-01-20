from drf_spectacular.utils import OpenApiResponse, extend_schema

from registry.serializers.apps import ApplicationSerializer

list_applications_schema = extend_schema(
    summary="List Applications",
    description="This lists all applications.",
    responses={
        200: OpenApiResponse(
            response=ApplicationSerializer(many=True),
            description="List of applications.",
        ),
    },
    tags=["Registry"],
)

create_application_schema = extend_schema(
    summary="Create Application",
    description="This creates a new application.",
    request=ApplicationSerializer,
    responses={
        201: OpenApiResponse(
            response=ApplicationSerializer,
            description="Application created successfully.",
        ),
    },
    tags=["Registry"],
)

retrieve_application_schema = extend_schema(
    summary="Retrieve Application",
    description="This retrieves an application by client_id.",
    responses={
        200: OpenApiResponse(
            response=ApplicationSerializer, description="Application details."
        ),
        404: OpenApiResponse(description="Application not found."),
    },
    tags=["Registry"],
)

destroy_application_schema = extend_schema(
    summary="Delete Application",
    description="This soft-deletes an application by client_id.",
    responses={
        200: OpenApiResponse(description="Application deleted successfully."),
        404: OpenApiResponse(description="Application not found."),
    },
    tags=["Registry"],
)
