from django.urls import path

from registry.urls import apps, tokens

app_name = "registry"

urlpatterns = apps.APPS_URLS + tokens.TOKENS_URLS

