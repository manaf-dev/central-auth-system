from django.contrib import admin

from registry.models.apps import Application
from registry.models.tokens import AccessToken, RefreshToken

# Register your models here.
admin.site.register(Application)
admin.site.register(AccessToken)
admin.site.register(RefreshToken)
