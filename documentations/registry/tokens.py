from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers


class TokenResponseSerializer(serializers.Serializer):
    """Serializer for the token response."""

    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    expires_in = serializers.IntegerField()


token_schema = extend_schema(
    summary="Request Access Token",
    description="Exchange client credentials for an access token.",
    request=inline_serializer(
        "TokenRequestSerializer",
        fields={
            "client_id": serializers.CharField(max_length=255),
            "client_secret": serializers.CharField(max_length=255),
        },
    ),
    responses={
        200: OpenApiResponse(
            response=TokenResponseSerializer,
            description="Access token and refresh token successfully created.",
        ),
        401: OpenApiResponse(description="Invalid client credentials provided."),
    },
    tags=["Registry"],
)

refresh_token_schema = extend_schema(
    summary="Refresh Access Token",
    description="Refresh an access token using a valid refresh token.",
    request=inline_serializer(
        "RefreshTokenRequestSerializer",
        fields={
            "refresh_token": serializers.CharField(max_length=255),
        },
    ),
    responses={
        200: OpenApiResponse(
            response=TokenResponseSerializer,
            description="New access and refresh tokens successfully created.",
        ),
        400: OpenApiResponse(description="Bad request, refresh_token not provided."),
        403: OpenApiResponse(description="Invalid or expired refresh token provided."),
    },
    tags=["Registry"],
)
