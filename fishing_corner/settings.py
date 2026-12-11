import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or get_random_secret_key()
DEBUG = False
ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost,[::1]").split(",")]
ROOT_URLCONF = "fishing_corner.urls"
WSGI_APPLICATION = "fishing_corner.wsgi.application"
INSTALLED_APPS = ["django.contrib.staticfiles", "rest_framework", "drf_spectacular", "drf_spectacular_sidecar", "catalog"]
STATIC_URL = "static/"
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware", "django.middleware.common.CommonMiddleware"]
STATIC_ROOT = BASE_DIR / "staticfiles"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
USE_TZ = True
TIME_ZONE = "Asia/Ho_Chi_Minh"
LANGUAGE_CODE = "vi"
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": ["catalog.authentication.FirebaseAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "catalog.errors.api_exception_handler",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Fishing Corner API",
    "DESCRIPTION": "API giới thiệu và quản lý dụng cụ câu cá.",
    "VERSION": "1.0.0",
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "SERVE_INCLUDE_SCHEMA": False,
}
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
FIREBASE_WEB_API_KEY = os.getenv("FIREBASE_WEB_API_KEY", "")
AUTH_EMULATOR = os.getenv("FIREBASE_AUTH_EMULATOR_HOST", "")
STORE_EMULATOR = os.getenv("FIRESTORE_EMULATOR_HOST", "")
if AUTH_EMULATOR or STORE_EMULATOR:
    if not (AUTH_EMULATOR and STORE_EMULATOR and FIREBASE_PROJECT_ID.startswith("demo-")):
        raise ImproperlyConfigured("Chế độ giả lập cần cả hai emulator và project ID bắt đầu bằng demo-.")
