from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.utils.exceptions import ValidationException
from core.utils.jwt_tokens import issue_app_token
from core.utils.validators import validate_posted_data
from documentations.registry.tokens import token_schema
from registry.services.apps import authenticate_application


class ApplicationAuthViewSet(viewsets.ViewSet):
    """
    Public endpoints for application authentication.
    No user authentication required - apps authenticate using their credentials.
    """

    permission_classes = [AllowAny]

    @token_schema
    def token(self, request):
        is_valid, errors = validate_posted_data(
            request.data, ["client_id", "client_secret"]
        )
        if not is_valid:
            raise ValidationException(errors)

        success, application, error = authenticate_application(
            str(request.data["client_id"]), str(request.data["client_secret"])
        )

        if not success:
            return Response(
                {"detail": "Authentication Failed", "error": error},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token = issue_app_token(app_client_id=application.client_id)
        context = {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": 3600,
        }
        return Response(context, status=status.HTTP_200_OK)
