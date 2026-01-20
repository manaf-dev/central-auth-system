from django.urls import path

from users.urls import users,authentication


app_name = "users"

# urlpatterns = users.USERS_URLS

URL_COMPONENTS = (
    users.USERS_URLS
    + authentication.AUTHENTICATION_URLS
    
)

urlpatterns = URL_COMPONENTS