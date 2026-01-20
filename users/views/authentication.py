import logging
import threading

from django.http import HttpRequest
from rest_framework import status, viewsets
from rest_framework.exceptions import NotAcceptable, NotFound
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from core.utils.emails import AuthenticationEmailUtils
from core.utils.exceptions import ValidationException
from core.utils.jwt_tokens import issue_access_token
from core.utils.validators import validate_posted_data
from documentations.users.authentications import (
    change_password_schema,
    confirm_password_reset_schema,
    request_password_reset_schema,
    user_employee_signup_schema,
    user_signin_schema,
    user_signup_schema,
    verify_email_schema,
)
from registry.authentication.apps_auth import ApplicationTokenAuthentication
from registry.permissions import IsAuthenticatedApplication
from registry.selectors.apps import get_application_by_client_id, user_app_membership
from users.selectors.accounts import get_user_by_id, user_info
from users.serializers.authentication import UserSignupSerializer
from users.services.accounts import authenticate_user, create_user_account
from users.services.authentication import (
    mint_refresh_token,
    refresh_token,
    signup_user_for_app,
    store_refresh_token,
)
from users.services.verification import (
    create_password_reset_token,
    reset_password,
    verify_email_token,
)

logger = logging.getLogger(__name__)

class AuthenticationViewset(viewsets.ViewSet):
    authentication_classes = [ApplicationTokenAuthentication]
    permission_classes = [IsAuthenticatedApplication]

    @user_signup_schema
    def signup(self, request):
        """
        Register a new regular user account.
        """
        serializer = UserSignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, otp, app = signup_user_for_app(
            app_client_id=request.app_client_id,
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            first_name=serializer.validated_data["first_name"],
            last_name=serializer.validated_data["last_name"],
            other_names=serializer.validated_data.get("other_names", ""),
            phone_number=serializer.validated_data.get("phone_number", ""),
        )

        # Send verification email with otp
        threading.Thread(
            target=AuthenticationEmailUtils().email_verification,
            args=[user, otp],
        ).start()

        context = {
            "user_id": str(user.id),
            "email": user.email,
            "app": app.name,
        }
        return Response(context, status=status.HTTP_201_CREATED)

    
    @user_signin_schema
    def sign_in(self, request: HttpRequest):
        """Sign in a user"""
        is_valid, errors = validate_posted_data(request.data, ["email", "password"])
        if not is_valid:
            raise ValidationException(errors)

        client_id = request.app_client_id
        user = authenticate_user(request.data["email"], request.data["password"])
        app = get_application_by_client_id(client_id)

        app_membership = user_app_membership(user, app)
        if not app_membership:
            context = {"detail": "user_not_active_for_app"}
            raise NotFound(context)

        access_token = issue_access_token(user_id=user.id, app_client_id=client_id)

        raw_rt, rt_hash, rt_exp = mint_refresh_token(
            user_id=user.id, app_client_id=client_id
        )
        store_refresh_token(
            user_id=user.id,
            app_client_id=client_id,
            token_hash=rt_hash,
            expires_at=rt_exp,
        )

        user_data = user_info(request, user)

        context = {
            "detail": "sign_in_successful",
            "user": user_data,
            "token": {"access_token": access_token, "refresh_token": raw_rt},
        }
        return Response(context, status=status.HTTP_200_OK)

    def refresh(self, request: HttpRequest):
        """Refresh token"""
        is_valid, errors = validate_posted_data(request.data, ["refresh_token"])
        if not is_valid:
            raise ValidationException(errors)

        new_refresh_token, user_id = refresh_token(
            raw_token=request.data["refresh_token"], client_id=request.app_client_id
        )

        new_access_token = issue_access_token(
            user_id=user_id, app_client_id=request.app_client_id
        )

        context = {
            "detail": "token_refreshed",
            "token": {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
            },
        }
        return Response(context, status=status.HTTP_200_OK)

    @verify_email_schema
    def verify_email(self, request: HttpRequest):
        """Verify a user's email"""
        is_valid, errors = validate_posted_data(request.data, ["email", "otp"])
        if not is_valid:
            raise ValidationException(errors)
        verified, user = verify_email_token(request.data["email"], request.data["otp"])
        if not verified:
            context = {"detail": "Verification failed"}
            raise NotAcceptable(context)

        email_thread = threading.Thread(
            target=AuthenticationEmailUtils().email_verified_confirmation,
            args=[user],
        )
        email_thread.start()

        context = {"detail": "Email verified successfully"}
        return Response(context, status=status.HTTP_200_OK)

    @change_password_schema
    def change_password(self, request: HttpRequest, user_id: str):
        is_valid, errors = validate_posted_data(
            request.data, ["current_password", "new_password"]
        )
        if not is_valid:
            raise ValidationException(errors)

        current_password = request.data.get("current_password")
        new_password = request.data.get("new_password")
        user = get_user_by_id(user_id)
        if not user:
            context = {
                "detail": "user not found",
                "errors": {
                    "email": [f"No user found with id {user_id}"],
                },
            }
            logger.warning("Password change failed: User ID %s not found", user_id)
            raise NotFound(context)

        if not user.check_password(current_password):
            context = {"detail": "incorrect_current_password"}
            logger.warning(
                "Password change failed for user ID %s: Incorrect current password",
                user_id,
            )
            raise NotAcceptable(context)

        user.set_password(new_password)
        user.save()
        logger.info("Password changed successfully for user ID %s", user_id)
        context = {"detail": "Password changed successfully"}
        return Response(context, status=status.HTTP_200_OK)

    @request_password_reset_schema
    def request_password_reset(self, request: HttpRequest):
        """Request a token for a user"""
        is_valid, errors = validate_posted_data(request.data, ["email"])
        if not is_valid:
            raise ValidationException(errors)

        user, token = create_password_reset_token(request.data["email"])
        if user and token:
            email_thread = threading.Thread(
                target=AuthenticationEmailUtils().password_reset_request,
                args=[user, token],
            )
            email_thread.start()

        context = {
            "detail": "If this email exists, you will receive a password reset link"
        }
        return Response(context, status=status.HTTP_200_OK)

    @confirm_password_reset_schema
    def confirm_password_reset(self, request: HttpRequest):
        """Reset a user's password"""
        is_valid, errors = validate_posted_data(
            request.data, ["email", "otp", "new_password"]
        )
        if not is_valid:
            raise ValidationException(errors)

        user = reset_password(
            request.data["email"], request.data["otp"], request.data["new_password"]
        )

        email_thread = threading.Thread(
            target=AuthenticationEmailUtils().password_reset_confirmation, args=[user]
        )
        email_thread.start()

        context = {"detail": "Password reset successful"}
        return Response(context, status=status.HTTP_200_OK)


class EmployeeAuthenticationViewset(viewsets.ViewSet):
    
    @user_employee_signup_schema
    def signup_employee(self, request):
        """
        Register a new employee account (organization email required).
        """
        serializer = UserSignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, otp = create_user_account(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            first_name=serializer.validated_data["first_name"],
            last_name=serializer.validated_data["last_name"],
            other_names=serializer.validated_data.get("other_names", ""),
            phone_number=serializer.validated_data["phone_number"],
            is_staff=True,
        )

        # Send verification email with token
        email_thread = threading.Thread(
            target=AuthenticationEmailUtils().email_verification,
            args=[user, otp],
        )
        email_thread.start()

        context = {"detail": "Account created successfully."}
        return Response(context, status=status.HTTP_201_CREATED)

    @user_signin_schema
    def sign_in_employee(self, request: HttpRequest):
        """Sign in a user"""
        is_valid, errors = validate_posted_data(request.data, ["email", "password"])
        if not is_valid:
            raise ValidationException(errors)

        user = authenticate_user(request.data["email"], request.data["password"])
        if not user.has_role("EMPLOYEE"):
            context = {"detail": "Access denied"}
            raise NotAcceptable(context)
        
        token = RefreshToken.for_user(user)
        user_data = user_info(request, user)
        context = {
            "detail": "Sign in successful",
            "user": user_data,
            "token": {"access": str(token.access_token), "refresh": str(token)},
        }
        return Response(context, status=status.HTTP_200_OK)

    @verify_email_schema
    def verify_employee_email(self, request: HttpRequest):
        """Verify a user's email"""
        is_valid, errors = validate_posted_data(request.data, ["email", "otp"])
        if not is_valid:
            raise ValidationException(errors)
        verified, user = verify_email_token(request.data["email"], request.data["otp"])
        if not verified:
            context = {"detail": "Verification failed"}
            raise NotAcceptable(context)

        email_thread = threading.Thread(
            target=AuthenticationEmailUtils().email_verified_confirmation,
            args=[user],
        )
        email_thread.start()

        context = {"detail": "Email verified successfully"}
        return Response(context, status=status.HTTP_200_OK)

    def request_employee_password_reset(self, request: HttpRequest):
        """Request a token for a user"""
        is_valid, errors = validate_posted_data(request.data, ["email"])
        if not is_valid:
            raise ValidationException(errors)

        user, token = create_password_reset_token(request.data["email"])
        if user and token:
            email_thread = threading.Thread(
                target=AuthenticationEmailUtils().password_reset_request,
                args=[user, token],
            )
            email_thread.start()

        context = {
            "detail": "If this email exists, you will receive a password reset link"
        }
        return Response(context, status=status.HTTP_200_OK)

    @confirm_password_reset_schema
    def confirm_employee_password_reset(self, request: HttpRequest):
        """Reset a user's password"""
        is_valid, errors = validate_posted_data(
            request.data, ["email", "otp", "new_password"]
        )
        if not is_valid:
            raise ValidationException(errors)

        user = reset_password(
            request.data["email"], request.data["otp"], request.data["new_password"]
        )

        email_thread = threading.Thread(
            target=AuthenticationEmailUtils().password_reset_confirmation, args=[user]
        )
        email_thread.start()

        context = {"detail": "Password reset successful"}
        return Response(context, status=status.HTTP_200_OK)