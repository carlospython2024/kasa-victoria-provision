import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .bold_local import read_bold_local


BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Define DJANGO_SECRET_KEY fuera del entorno local.")
    SECRET_KEY = "django-insecure-kasa-victoria-local-development-only"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")

INSTALLED_APPS = [
    "eventos",
    "wagtail.contrib.forms",
    "wagtail.contrib.redirects",
    "wagtail.embeds",
    "wagtail.sites",
    "wagtail.users",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "wagtail.admin",
    "wagtail",
    "modelcluster",
    "taggit",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "wagtail.contrib.redirects.middleware.RedirectMiddleware",
]
ROOT_URLCONF = "kasa.urls"
WSGI_APPLICATION = "kasa.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": BASE_DIR / "db.sqlite3",
}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "es"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
WAGTAIL_SITE_NAME = "Kasa Victoria"
WAGTAILADMIN_BASE_URL = os.environ.get("WAGTAILADMIN_BASE_URL", "http://127.0.0.1:8000")

BOLD_LOCAL = read_bold_local(BASE_DIR) if DEBUG else {}
BOLD_TEST_ENABLED = os.environ.get("BOLD_TEST_ENABLED", "1" if BOLD_LOCAL else "0") == "1"
BOLD_TEST_API_KEY = os.environ.get("BOLD_TEST_API_KEY", BOLD_LOCAL.get("api_key", "")).strip()
BOLD_TEST_SECRET_KEY = os.environ.get("BOLD_TEST_SECRET_KEY", BOLD_LOCAL.get("secret_key", "")).strip()
BOLD_TEST_RETURN_ORIGIN = os.environ.get("BOLD_TEST_RETURN_ORIGIN", "").rstrip("/")
BOLD_TEST_FLOW = os.environ.get("BOLD_TEST_FLOW", "link")

ORDER_NOTICE_EMAIL = os.environ.get("ORDER_NOTICE_EMAIL", "")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "webmaster@localhost")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
EMAIL_TIMEOUT = 12
ORDER_WHATSAPP = {
    "recipient": os.environ.get("ORDER_WHATSAPP_RECIPIENT", ""),
    "phone_id": os.environ.get("ORDER_WHATSAPP_PHONE_ID", ""),
    "token": os.environ.get("ORDER_WHATSAPP_TOKEN", ""),
    "version": os.environ.get("ORDER_WHATSAPP_API_VERSION", ""),
    "template": os.environ.get("ORDER_WHATSAPP_TEMPLATE", ""),
    "language": os.environ.get("ORDER_WHATSAPP_LANGUAGE", "es"),
}
BIRTHDAY_WHATSAPP_RECIPIENT = os.environ.get("BIRTHDAY_WHATSAPP_RECIPIENT", "").strip()
BIRTHDAY_WHATSAPP_TEMPLATE = os.environ.get("BIRTHDAY_WHATSAPP_TEMPLATE", "recordatorio_cumpleanos").strip()
BIRTHDAY_WHATSAPP_LANGUAGE = os.environ.get("BIRTHDAY_WHATSAPP_LANGUAGE", "es").strip()
