from django.urls import path

from registry.views.tokens import ApplicationAuthViewSet

TOKENS_URLS = [
    path(
        "token/",
        ApplicationAuthViewSet.as_view({"post": "token"}),
        name="get_token",
    ),
]
