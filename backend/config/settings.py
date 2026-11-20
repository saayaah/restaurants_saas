"""Django settings for the Restaurant Operations SaaS backend.

All secrets and environment-specific values come from environment variables
(see backend/.env.example). Nothing secret is hard-coded here.
"""
import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY is not set. Copy backend/.env.example to backend/.env.")

DEBUG = env_bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "daphne",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "corsheaders",
    "apps.core",
    "apps.accounts",
    "apps.restaurants",
    "apps.menu",
    "apps.tables",
    "apps.dining",
    "apps.customers",
    "apps.ordering",
    "channels",
    "apps.realtime",
    "apps.billing",
    "apps.commissions",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    },
]

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if not DATABASE_URL:
    raise ImproperlyConfigured("DATABASE_URL is not set. Copy backend/.env.example to backend/.env.")

DATABASES = {
    "default": dj_database_url.parse(DATABASE_URL, conn_max_age=60, conn_health_checks=True),
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Restaurant Operations SaaS API",
    "DESCRIPTION": "REST API for owners, kitchen staff, customers and platform administration.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173")

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

from datetime import timedelta  # noqa: E402

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "sub",
}

# Verification codes (D-013, D-013b). Only a hash of each code is stored.
OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_SECONDS = 60
# Key for the guest identity HMAC used to recognise a returning guest (D-028, D-049).
# Must be a long random secret, separate from DJANGO_SECRET_KEY. Never commit it.
DINING_IDENTITY_KEY = os.environ.get("DINING_IDENTITY_KEY", "")
if not DINING_IDENTITY_KEY:
    raise ImproperlyConfigured("DINING_IDENTITY_KEY is not set. Add it to backend/.env (see .env.example).")

# Delivery backend. Production must set a real provider path (D-005).
# Local development may use apps.accounts.delivery.ConsoleSender (DEBUG only).
OTP_SENDER = os.environ.get("OTP_SENDER", "apps.accounts.delivery.DisabledSender")
# Production: OTP_SENDER=apps.accounts.delivery.ProviderSender (email via Brevo; SMS via SMS_SENDER).
SMS_SENDER = os.environ.get("SMS_SENDER", "apps.accounts.delivery.DisabledSender")
EMAIL_API_KEY = os.environ.get("EMAIL_API_KEY", "")
EMAIL_FROM = os.environ.get("EMAIL_FROM", "")
EMAIL_FROM_NAME = os.environ.get("EMAIL_FROM_NAME", "Restaurant SaaS")

# Live updates (D-006). Development uses the in-memory layer, which works within one server process.
# Production must use a Postgres-based channel layer, to be chosen and verified before go-live.
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# Platform commission (Phase 7). Demo values: replace before go-live.
COMMISSION_PER_ORDER_PAISE = 100                     # ₹1 per completed order
COMMISSION_UPI_ID = os.environ.get("COMMISSION_UPI_ID", "demo-platform@upi")
COMMISSION_PAYEE_NAME = os.environ.get("COMMISSION_PAYEE_NAME", "Restaurant Platform (Demo)")
COMMISSION_GRACE_DAYS = 3                             # due date = statement date + 3 days

# Platform commission payment (Phase 7). The restaurant pays by UPI QR to this account, outside the
# software. The software never receives money. Set these in .env; they appear on the payment QR code.
PLATFORM_UPI_ID = os.environ.get("PLATFORM_UPI_ID", "")
PLATFORM_UPI_NAME = os.environ.get("PLATFORM_UPI_NAME", "")
COMMISSION_PAISE_PER_ORDER = 100   # D-016: ₹1 per completed order
PAYMENT_GRACE_DAYS = 3             # counted from the statement date

# Login protection (Phase 8). The cache lives in the database, so no Redis is needed.
# Run `python manage.py createcachetable` once.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "rs_cache",
    }
}
LOGIN_MAX_FAILURES_PER_PHONE = 5
LOGIN_MAX_FAILURES_PER_IP = 30
LOGIN_LOCK_SECONDS = 15 * 60

# Hardening that is safe in development too. Production-only settings are set in Phase 9.
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_HTTPONLY = True

# Registration codes (client requirement). Email code is always required.
# Turn this on (REGISTRATION_PHONE_CODE_REQUIRED=true in .env) only once an SMS provider is connected.
REGISTRATION_PHONE_CODE_REQUIRED = os.environ.get("REGISTRATION_PHONE_CODE_REQUIRED", "false").lower() == "true"
