import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

BASE_DIR = Path(__file__).resolve().parent.parent
# The pipeline's server-side state (inboxes, queues, archives). In the container on the OVH server these are Docker
# volumes mounted outside the code (config/deploy.yml), so a deploy never replaces them; on PythonAnywhere and
# locally they stay where they always were.
PIPELINE_DATA_DIR = Path(os.environ.get("PIPELINE_DATA_DIR") or BASE_DIR / "pipeline" / "data")
PIPELINE_PRIVATE_DATA_DIR = Path(
    os.environ.get("PIPELINE_PRIVATE_DATA_DIR") or BASE_DIR / "pipeline" / "data_private"
)
# The episode metadata archive is committed to git (pipeline/data/.gitignore), so it is read from the code, not from
# the data volume: `generate --ep_meta`, commit and push, deploy, then `update --ep_meta`.
PIPELINE_EP_ARCHIVE = BASE_DIR / "pipeline" / "data" / "kt_ep_archive.jsonl"


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes", "on"}


SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = env_bool("DEBUG")

_api_host = urlparse(os.environ["SERVER_BASE_URL"]).hostname
# EXTRA_ALLOWED_HOSTS (comma-separated) adds hosts, e.g. api-next.punchnotes.app beside api. during a cut-over.
_extra_hosts = [h.strip() for h in os.environ.get("EXTRA_ALLOWED_HOSTS", "").split(",") if h.strip()]
ALLOWED_HOSTS = ["localhost", "127.0.0.1"] + ([_api_host] if _api_host else []) + _extra_hosts

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "pipeline",
    "api",
]

LOCAL_FRONTEND_URL = os.environ["LOCAL_FRONTEND_URL"]
PRODUCTION_FRONTEND_URL = os.environ.get("PRODUCTION_FRONTEND_URL")

FRONTEND_ORIGINS = [origin for origin in [LOCAL_FRONTEND_URL, PRODUCTION_FRONTEND_URL] if origin]
CORS_ALLOWED_ORIGINS = FRONTEND_ORIGINS
CSRF_TRUSTED_ORIGINS = FRONTEND_ORIGINS

MIDDLEWARE = [
    # The OVH server's deploy health check: answers before anything reads the Host header.
    "config.middleware.UpCheckMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # Admin and DRF static files, in the container and on PythonAnywhere alike.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # Behind Cloudflare Tunnel only (TRUST_CF_CONNECTING_IP): the visitor's address from CF-Connecting-IP, before
    # anything (the throttles) reads it.
    "config.middleware.CloudflareClientMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.NoCacheApiMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ["DB_HOST"],
        "PORT": os.environ["DB_PORT"],
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

PIPELINE_API_KEY = os.environ["PIPELINE_API_KEY"]
SERVER_BASE_URL = os.environ["SERVER_BASE_URL"]
LOCAL_SERVER_URL = os.environ["LOCAL_SERVER_URL"]
HF_API_KEY = os.environ["punchnotes_embedding_token"]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": os.environ.get("DRF_ANON_THROTTLE_RATE", "300/hour"),
        "user": os.environ.get("DRF_USER_THROTTLE_RATE", "2000/hour"),
        "catalogue": os.environ.get("DRF_CATALOGUE_THROTTLE_RATE", "120/min"),
        "search": os.environ.get("DRF_SEARCH_THROTTLE_RATE", "60/min"),
        "plagiarism": os.environ.get("DRF_PLAGIARISM_THROTTLE_RATE", "10/hour"),
    },
}

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", not DEBUG)
SECURE_PROXY_SSL_HEADER = (
    ("HTTP_X_FORWARDED_PROTO", "https")
    if env_bool("TRUST_X_FORWARDED_PROTO", not DEBUG)
    else None
)
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0" if DEBUG else "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", not DEBUG)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", False)
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", not DEBUG)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", not DEBUG)
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
X_FRAME_OPTIONS = "DENY"
# `check --deploy` is the container's start gate (bin/docker-entrypoint), so a warning that is a decision, not an
# oversight, is silenced by name; remove an entry the day the decision changes.
SILENCED_SYSTEM_CHECKS = [
    # SECURE_HSTS_PRELOAD. Preload is a one-way commitment binding every present and future subdomain to HTTPS, and
    # it takes a manual submission to hstspreload.org that nothing here performs (freethedesk decides the same).
    "security.W021",
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Hashed, compressed static files served by WhiteNoise wherever DEBUG is off. Chosen from DEBUG at import, not left
# to the test runner (which turns DEBUG off later): local work and the suite read the plain files, while
# `collectstatic` on a server and in the container image writes the manifest production reads.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "mediafiles"
# Django serves /media/ itself only where SERVE_MEDIA is on: in the container on the OVH server, which has no
# PythonAnywhere static-files mapping (config/urls.py). Off on PythonAnywhere, where the mapping serves it.
SERVE_MEDIA = env_bool("SERVE_MEDIA", False)

# On only on the OVH server, where Cloudflare Tunnel is the one way in and so Cloudflare's CF-Connecting-IP is the
# visitor's address (config.middleware.CloudflareClientMiddleware). Off on PythonAnywhere, where `api.` is DNS-only
# and anybody can send the header.
TRUST_CF_CONNECTING_IP = env_bool("TRUST_CF_CONNECTING_IP", False)

# Everything to stderr, so `kamal app logs` (and PythonAnywhere's error log) shows Django's warnings and errors.
# Django's own default sends nothing anywhere when DEBUG is off.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "{levelname} {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
    "loggers": {"django": {"handlers": ["console"], "level": "INFO", "propagate": False}},
}
