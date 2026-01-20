from django.urls import path

from core.views.jwks import jwks_view

JWKS_URL = [
    path(".well-known/jwks.json", jwks_view, name="jwks"),
]
