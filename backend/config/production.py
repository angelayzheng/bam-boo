"""Django settings for the Fly.io Machine."""

import os
from pathlib import Path

from .settings import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

ALLOWED_HOSTS = ["127.0.0.1"]
if app_name := os.environ.get("FLY_APP_NAME"):
    ALLOWED_HOSTS.append(f"{app_name}.fly.dev")
ALLOWED_HOSTS.extend(
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
)
CSRF_TRUSTED_ORIGINS = []
CORS_ALLOWED_ORIGINS = []

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Use Django's default SMTP backend in production. The app has no email flows.
MAILERS = {"default": {}}

DATA_DIR = Path("/data")
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        "OPTIONS": {"timeout": 20},
    }
}
MEDIA_ROOT = DATA_DIR / "media"
MEDIA_URL = "/media/"
