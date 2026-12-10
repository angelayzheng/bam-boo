"""Test runner with fast password hashing for non-security tests."""

from django.conf import settings
from django.test.runner import DiscoverRunner


class FastPasswordTestRunner(DiscoverRunner):
    """Keep authentication tests fast without changing production settings."""

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        settings.PASSWORD_HASHERS = [
            "django.contrib.auth.hashers.MD5PasswordHasher",
        ]
