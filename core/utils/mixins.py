from django.shortcuts import redirect
from django.views.generic import View

from core.selectors.documentation import get_api_accessor_by_email


class DeveloperAccessRequiredMixin(View):
    def dispatch(self, request, *args, **kwargs):
        email = request.session.get("developer_email")
        access_key = request.session.get("developer_access_key")

        if not email or not access_key:
            return redirect("api-home")

        developer = get_api_accessor_by_email(email)
        if not developer or developer.access_key != access_key:
            return redirect("api-home")

        return super().dispatch(request, *args, **kwargs)
