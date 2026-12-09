from django.http import HttpResponse
from django.urls import re_path


def unavailable_media(request, path):
    return HttpResponse(status=404)


urlpatterns = [
    re_path(r"^media/(?P<path>.*)$", unavailable_media),
]
