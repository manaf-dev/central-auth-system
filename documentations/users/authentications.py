from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers

from users.serializers.accounts import UserAccountSerializer
from users.serializers.authentication import UserSignupSerializer

user_signup_schema = extend_schema(
    summary="User Sign Up",
    description="User Sign Up",
    request=UserSignupSerializer,
    responses={201: OpenApiResponse(description="User created successfully")},
    tags=["Authentication"],
)

user_employee_signup_schema = extend_schema(
    summary="Employee User Sign Up",
    description="Employee User Sign Up. This is for users with an organization email.",
    request=UserSignupSerializer,
    responses={201: OpenApiResponse(description="User created successfully")},
    tags=["Authentication"],
)

user_signin_schema = extend_schema(
    summary="User Sign In",
    description="User Sign In",
    request=inline_serializer(
        name="UserSignInSerializer",
        fields={
            "email": serializers.EmailField(),
            "password": serializers.CharField(),
        },
    ),
    responses={
        200: OpenApiResponse(
            response=inline_serializer(
                name="UserSignInResponseSerializer",
                fields={
                    "detail": serializers.CharField(),
                    "user": UserAccountSerializer(),
                    "token": inline_serializer(
                        name="TokenSerializer",
                        fields={
                            "access": serializers.CharField(),
                            "refresh": serializers.CharField(),
                        },
                    ),
                },
            ),
            description="Sign in successful",
        ),
        401: OpenApiResponse(description="Authentication Failed"),
    },
    tags=["Authentication"],
)

verify_email_schema = extend_schema(
    summary="Verify Email",
    description="Verify user's email with OTP.",
    request=inline_serializer(
        name="VerifyEmailSerializer",
        fields={"email": serializers.EmailField(), "otp": serializers.CharField()},
    ),
    responses={
        200: OpenApiResponse(description="Email verified successfully"),
        406: OpenApiResponse(description="Verification failed"),
    },
    tags=["Authentication"],
)

request_password_reset_schema = extend_schema(
    summary="Request Password Reset",
    description="Request a password reset token to be sent to user's email.",
    request=inline_serializer(
        name="RequestPasswordResetSerializer",
        fields={"email": serializers.EmailField()},
    ),
    responses={
        200: OpenApiResponse(
            description="If this email exists, you will receive a password reset link"
        )
    },
    tags=["Authentication"],
)

confirm_password_reset_schema = extend_schema(
    summary="Confirm Password Reset",
    description="Confirm password reset with OTP.",
    request=inline_serializer(
        name="ConfirmPasswordResetSerializer",
        fields={
            "email": serializers.EmailField(),
            "otp": serializers.CharField(),
            "new_password": serializers.CharField(),
        },
    ),
    responses={
        200: OpenApiResponse(description="Password reset successful"),
        406: OpenApiResponse(description="Not Acceptable"),
    },
    tags=["Authentication"],
)

change_password_schema = extend_schema(
    summary="Change Password",
    description="Change user's password.",
    request=inline_serializer(
        name="ChangePasswordSerializer",
        fields={
            "current_password": serializers.CharField(),
            "password": serializers.CharField(),
        },
    ),
    responses={
        200: OpenApiResponse(description="password_changed"),
        400: OpenApiResponse(description="missing required data"),
        404: OpenApiResponse(description="user not found"),
        406: OpenApiResponse(description="incorrect_current_password"),
    },
    tags=["Authentication"],
)
