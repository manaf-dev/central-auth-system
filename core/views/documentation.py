"""
This module contains the basic view functions that do not really matter to the
api endpoints but provide some needed information
"""

import threading

from django.http import HttpRequest
from django.shortcuts import redirect, render
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from core.selectors.documentation import get_api_accessor_by_email
from core.services.documentation import create_api_access_key, update_api_access_key
from core.utils.emails import DocumentationEmailUtils
from core.utils.mixins import DeveloperAccessRequiredMixin
from core.utils.scripts import generate_password
from core.utils.validators import is_psynthax_employee


def home(request: HttpRequest):
    """Home page of CAS documentation"""

    login_page = "core/documentation/home.html"

    if request.method == "POST":
        email = request.POST.get("email")
        access_key = request.POST.get("access_key")
        if not email or not access_key:
            context = {"error": "Missing required input data"}
            return render(request, login_page, context)

        if not is_psynthax_employee(email):
            context = {"error": "Invalid email"}
            return render(request, login_page, context)

        developer = get_api_accessor_by_email(email)
        if not developer:
            context = {"error": "You do not have access to this resource"}
            return render(request, login_page, context)

        if developer.access_key != access_key:
            context = {"error": "Invalid access credentials"}
            return render(request, login_page, context)

        # Store email and access key in session
        request.session["developer_email"] = email
        request.session["developer_access_key"] = access_key

        return redirect("api-documentation")
    return render(request, login_page)


def get_access_key(request: HttpRequest):
    """Get access key for documentation"""

    get_access_key_page = "core/documentation/get-access-key.html"

    if request.method == "POST":
        email = request.POST.get("email")
        if not is_psynthax_employee(email):
            context = {
                "status": "Failed",
                "error": "Invalid email",
            }
            return render(request, get_access_key_page, context)

        access_key = generate_password(8)

        emailer = threading.Thread(
            target=DocumentationEmailUtils().email_documentation_access_key,
            args=[email, access_key],
        )
        emailer.start()

        developer = get_api_accessor_by_email(email)
        if developer:
            updated, error = update_api_access_key(
                {"access_key": access_key}, instance=developer
            )
            context = {
                "status": f"{'Success' if updated else 'Failed'}",
                "error": error,
            }
        else:
            created, error = create_api_access_key(
                {"email": email, "access_key": access_key}
            )
            context = {
                "status": f"{'Success' if created else 'Failed'}",
                "error": error,
            }

        return render(request, get_access_key_page, context)

    else:
        return render(request, get_access_key_page)


class DocumentationSchemaView(DeveloperAccessRequiredMixin, SpectacularAPIView):
    pass


class DocumentationUIView(DeveloperAccessRequiredMixin, SpectacularSwaggerView):
    pass
