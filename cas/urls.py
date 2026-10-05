"""
URL configuration for cas project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core.views.documentation import (
    DocumentationSchemaView,
    DocumentationUIView,
    get_access_key,
    home,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # Custom app urls
    path("api/registry/", include("registry.urls")),
    path("api/users/", include("users.urls")),
    path("api/core/", include("core.urls")),
    # Documentation
    path("", home, name="api-home"),
    path("documentation/access-key/", get_access_key, name="get-access-key"),
    path("api/schema/", DocumentationSchemaView.as_view(), name="schema"),
    path(
        "api/documentation/",
        DocumentationUIView.as_view(url_name="schema"),
        name="api-documentation",
    ),
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
