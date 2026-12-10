"""Django settings for the isolated Playwright end-to-end environment.

This module only overrides runtime state owned by the E2E suite. Production and
local development keep using ``config.settings`` unchanged.
"""

import os
from pathlib import Path

from .settings import *  # noqa: F403

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ALLOWED_ORIGINS = list(CSRF_TRUSTED_ORIGINS)

E2E_ROOT = Path(os.environ.get("BAMBOO_E2E_ROOT", BASE_DIR / ".e2e"))
BAMBOO_E2E_TODAY = os.environ.get("BAMBOO_E2E_TODAY")

DATABASES["default"]["NAME"] = Path(
    os.environ.get("BAMBOO_E2E_DB", E2E_ROOT / "db.sqlite3")
)

MEDIA_ROOT = Path(os.environ.get("BAMBOO_E2E_MEDIA_ROOT", E2E_ROOT / "media"))

# Seeded E2E accounts do not need production-strength hashing.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
