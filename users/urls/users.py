from django.urls import path

from users.views.accounts import UserAccountEmployeeViewset, UserViewset

USERS_URLS = [
    path(
        "accounts/<str:user_id>/info/",
        UserViewset.as_view({"get": "retrieve_account"}),
        name="retrieve_account",
    ),
    path(
        "accounts/<str:user_id>/update/",
        UserViewset.as_view({"put": "update_user"}),
        name="update_account",
    ),
    path(
        "employee/accounts/", UserAccountEmployeeViewset.as_view({"get": "list_users"})
    ),
    path(
        "employee/accounts/<str:user_id>/",
        UserAccountEmployeeViewset.as_view({"get": "retrieve"}),
    ),
]
