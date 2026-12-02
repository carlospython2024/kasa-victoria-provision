import os

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

from .settings import *


def required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Define {name} en el entorno de Render.")
    return value


DEBUG = False
SECRET_KEY = required_env("DJANGO_SECRET_KEY")
render_host = required_env("RENDER_EXTERNAL_HOSTNAME")
ALLOWED_HOSTS = [render_host]
WAGTAILADMIN_BASE_URL = f"https://{render_host}"
BOLD_TEST_RETURN_ORIGIN = WAGTAILADMIN_BASE_URL

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600

DATABASES = {
    "default": dj_database_url.parse(required_env("DATABASE_URL"), ssl_require=True),
}
INSTALLED_APPS = [*INSTALLED_APPS, "django.contrib.postgres"]

MIDDLEWARE = [
    MIDDLEWARE[0],
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],
]

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": required_env("NEON_STORAGE_BUCKET"),
            "endpoint_url": required_env("AWS_ENDPOINT_URL_S3"),
            "region_name": required_env("AWS_REGION"),
            "access_key": required_env("AWS_ACCESS_KEY_ID"),
            "secret_key": required_env("AWS_SECRET_ACCESS_KEY"),
            "addressing_style": "path",
            "signature_version": "s3v4",
            "file_overwrite": False,
        },
    },
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
