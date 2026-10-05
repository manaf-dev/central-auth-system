from rest_framework import status, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from documentations.users.accounts import list_users_schema, retrieve_user_schema
from registry.authentication.apps_auth import ApplicationTokenAuthentication
from registry.permissions import IsAuthenticatedApplication
from registry.selectors.apps import get_application_by_client_id, user_app_membership
from users.access_policies import UserAccessPolicy
from users.selectors.accounts import get_user_by_id, get_users, user_info
from users.serializers.accounts import UserAccountSerializer


class UserViewset(viewsets.ViewSet):
    authentication_classes = [ApplicationTokenAuthentication]  # noqa: RUF012
    permission_classes = [IsAuthenticatedApplication]  # noqa: RUF012

    @retrieve_user_schema
    def retrieve_account(self, request, user_id):
        app = get_application_by_client_id(request.app_client_id)
        user = get_user_by_id(user_id)

        if not user:
            context = {"detail": "user_not_found"}
            raise NotFound(context)

        app_membership = user_app_membership(user, app)

        if not app_membership:
            context = {"detail": "membership_not_found"}
            raise NotFound(context)
        context = user_info(request, user)
        return Response(context, status=status.HTTP_200_OK)

    def update_user(self, request, user_id):
        app = get_application_by_client_id(request.app_client_id)
        user = get_user_by_id(user_id)

        if not user:
            context = {"detail": "user_not_found"}
            raise NotFound(context)

        app_membership = user_app_membership(user, app)

        if not app_membership:
            context = {"detail": "membership_not_found"}
            raise NotFound(context)

        serializer = UserAccountSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        context = user_info(request, user)

        return Response(context, status=status.HTTP_200_OK)


class UserAccountEmployeeViewset(viewsets.ViewSet):
    authentication_classes = [ApplicationTokenAuthentication]  # noqa: RUF012
    permission_classes = [IsAuthenticatedApplication, UserAccessPolicy]  # noqa: RUF012

    @list_users_schema
    def list_users(self, request):
        users = user_info(request, get_users(), many=True)
        return Response(users, status=status.HTTP_200_OK)

    @retrieve_user_schema
    def retrieve(self, request, user_id):
        user = get_user_by_id(user_id)

        if not user:
            context = {"detail": "User not found"}
            raise NotFound(context)

        info = user_info(request, user)

        return Response(info, status=status.HTTP_200_OK)
