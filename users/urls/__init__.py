from users.urls import authentication, users

app_name = "users"

# urlpatterns = users.USERS_URLS

URL_COMPONENTS = users.USERS_URLS + authentication.AUTHENTICATION_URLS

urlpatterns = URL_COMPONENTS
