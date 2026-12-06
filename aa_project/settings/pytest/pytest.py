# ruff: noqa: F403

import os

from django.contrib.auth.hashers import BasePasswordHasher

from aa_project.settings.base import *


# Postgres Testing Database Configuration. Uses in-memory DB
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.getenv("POSTGRES_HOST", "postgres"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "TEST": {
            "NAME": "test_portfolio_db",
        },
    }
}

# GitHub Actions Postgres
if "GITHUB_RUN_ID" in os.environ:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql_psycopg2",
            "NAME": "github_actions",
            "USER": "postgres",
            "PASSWORD": "postgres",
            "HOST": "127.0.0.1",
            "PORT": "5432",
        },
        "TEST": {
            "NAME": "test_portfolio_db",
        },
    }

# Ensures tests are never sending actual emails
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    },
}

# Ensures tests have access to a password for tests from the environment
PYTEST_TEST_PASSWORD = os.environ["PYTEST_TEST_PASSWORD"]

# Override back to default storage since tests do not run `collectstatic`
STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


# Eliminates warning about missing staticfiles directory
WHITENOISE_AUTOREFRESH = True


# A less secure password hasher used for testing to enable faster test runs
class SimplePasswordHasher(BasePasswordHasher):
    """
    A simple password hasher which is deliberately insecure since we do
    not care about the security of passwords being set during the
    running of tests.
    """

    algorithm = "dumb"  # This attribute is needed by the base class.

    def salt(self):
        return ""

    def encode(self, password, salt):
        return f"dumb$${password}"

    def verify(self, password, encoded):
        algorithm, hash = encoded.split("$$", 1)
        assert algorithm == "dumb"
        return password == hash

    def safe_summary(self, encoded):
        """This is an unsafe version"""
        return {"algorithm": "dumb", "hash": encoded.split("$", 2)[2]}


PASSWORD_HASHERS = ("aa_project.settings.pytest.pytest.SimplePasswordHasher",)

# Celery Settings
CELERY_ALWAYS_EAGER = True
CELERY_EAGER_PROPAGATES_EXCEPTIONS = True
CELERY_BROKER = "memory://"

# Disable Axes so it doesn't prevent view testing
AXES_ENABLED = False

# Email Token Settings
EMAIL_CHALLENGE_EXPIRATION_IN_SECS = 60 * 5
EMAIL_TOKEN_EXPIRATION_IN_SECS = 60 * 60 * 24 * 28
