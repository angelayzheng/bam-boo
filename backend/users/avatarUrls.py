from django.urls import path

from users.adapters.views import list_avatars

urlpatterns = [
    path("", list_avatars, name="avatars"),
]
