import logging

from rest_framework import status, viewsets
from rest_framework.response import Response

from documentations.registry.apps import (
    create_application_schema,
    destroy_application_schema,
    list_applications_schema,
    retrieve_application_schema,
)
from registry.access_policies import ApplicationAccessPolicy
from registry.selectors.apps import (
    get_application_by_client_id,
    get_application_info,
    list_applications,
)
from registry.serializers.apps import ApplicationSerializer
from registry.services.apps import create_application, delete_application

logger = logging.getLogger(__name__)


class ApplicationViewSet(viewsets.ViewSet):
    permission_classes = [ApplicationAccessPolicy]  # noqa: RUF012

    @list_applications_schema
    def list(self, request):
        applications = get_application_info(request, list_applications(), many=True)
        logger.info(
            f"Listed {len(applications)} applications for user {request.user.email}"
        )
        return Response(applications, status=status.HTTP_200_OK)

    @create_application_schema
    def create(self, request):
        serializer = ApplicationSerializer(
            data=request.data, context={"action": "create"}
        )
        serializer.is_valid(raise_exception=True)
        application, client_secret = create_application(
            serializer.validated_data["name"],
            request.user.id,
        )

        context = get_application_info(request, application)
        context["client_secret"] = client_secret
        context["detail"] = "Application created successfully"

        return Response(context, status=status.HTTP_201_CREATED)

    @retrieve_application_schema
    def retrieve(self, request, client_id):
        application = get_application_by_client_id(client_id)

        if not application:
            return Response(
                {"error": "Application not found"}, status=status.HTTP_404_NOT_FOUND
            )

        logger.info(
            f"Retrieved application {application.name} for user {request.user.email}"
        )
        context = get_application_info(request, application)
        return Response(context, status=status.HTTP_200_OK)

    @destroy_application_schema
    def destroy(self, request, client_id):
        """Delete (soft delete) an application."""
        success = delete_application(client_id)
        if not success:
            return Response(
                {"error": "Application not found"}, status=status.HTTP_404_NOT_FOUND
            )

        logger.info(
            f"{request.user.email} soft-deleted application with client_id {client_id}"
        )

        return Response(
            {"detail": "Application deleted successfully"}, status=status.HTTP_200_OK
        )
