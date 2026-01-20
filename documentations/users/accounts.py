from drf_spectacular.utils import OpenApiResponse, extend_schema

from users.serializers.accounts import UserAccountSerializer

list_users_schema = extend_schema(
    summary="List Users",
    description="This lists all users",
    responses={
        200: OpenApiResponse(
            UserAccountSerializer(many=True),
        ),
    },
    tags=["User"],
)

retrieve_user_schema = extend_schema(
    summary="Get User",
    description="This gets a user",
    responses={
        200: OpenApiResponse(
            UserAccountSerializer(),
        ),
    },
    tags=["User"],
)
