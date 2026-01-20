from django.urls import path

from users.views.authentication import (
    AuthenticationViewset,
    EmployeeAuthenticationViewset,
)

AUTHENTICATION_URLS = [
    path(
        "auth/signup/",
        AuthenticationViewset.as_view({"post": "signup"}),
    ),
    path(
        "auth/login/",
        AuthenticationViewset.as_view({"post": "sign_in"}),
    ),
    path(
        "auth/token/refresh/",
        AuthenticationViewset.as_view({"post": "refresh"}),
    ),
    path(
        "auth/verify-email/",
        AuthenticationViewset.as_view({"post": "verify_email"}),
    ),
    path(
        "auth/password/<str:user_id>/change/",
        AuthenticationViewset.as_view({"put": "change_password"}),
    ),
    path(
        "auth/password/request-reset/",
        AuthenticationViewset.as_view({"post": "request_password_reset"}),
    ),
    path(
        "auth/password/reset-confirm/",
        AuthenticationViewset.as_view({"post": "confirm_password_reset"}),
    ),
    path(
        "auth/signup/employee/",
        EmployeeAuthenticationViewset.as_view({"post": "signup_employee"}),
    ),
    path(
        "auth/login/employee/",
        EmployeeAuthenticationViewset.as_view({"post": "sign_in_employee"}),
    ),
    path(
        "auth/verify-email/employee/",
        EmployeeAuthenticationViewset.as_view({"post": "verify_employee_email"}),
    ),
    path(
        "auth/password/employee/request-reset/",
        EmployeeAuthenticationViewset.as_view(
            {"post": "request_employee_password_reset"}
        ),
    ),
    path(
        "auth/password/employee/reset-confirm/",
        EmployeeAuthenticationViewset.as_view(
            {"post": "confirm_employee_password_reset"}
        ),
    ),
]
