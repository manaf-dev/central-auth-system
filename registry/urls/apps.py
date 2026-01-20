from django.urls import path

from registry.views.apps import ApplicationViewSet

APPS_URLS = [
    path(
        "apps/list/",
        ApplicationViewSet.as_view({"get": "list"}),
        name="list_applications",
    ),
    path(
        "apps/create/",
        ApplicationViewSet.as_view({"post": "create"}),
        name="create_applications",
    ),
    path(
        "apps/<str:client_id>/retrieve/",
        ApplicationViewSet.as_view({"get": "retrieve"}),
        name="retrieve_application",
    ),
    path(
        "apps/<str:client_id>/delete/",
        ApplicationViewSet.as_view({"delete": "destroy"}),
        name="delete_application",
    ),
]
