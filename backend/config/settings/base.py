"""
Shared settings. Never import this directly — use config.settings.dev or
config.settings.prod, which layer environment-specific overrides on top.
"""
from datetime import timedelta
from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("SECRET_KEY", default="dev-insecure-secret-key-only-for-local-development-not-for-prod")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

REDIS_URL = config("REDIS_URL", default="")
DATABASE_URL = config("DATABASE_URL", default="")

INSTALLED_APPS = [
    "daphne",  # must precede staticfiles: makes `runserver` ASGI/WebSocket-capable in dev
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third-party
    "rest_framework",
    "rest_framework_simplejwt",
    "drf_spectacular",
    "corsheaders",
    "django_filters",
    "channels",
    "django_otp",
    "django_otp.plugins.otp_totp",
    # syvantra apps
    "apps.core",
    "apps.accounts",
    "apps.clans",
    "apps.matches",
    "apps.elo",
    "apps.matchmaking",
    "apps.maps",
    "apps.trust",
    "apps.moderation",
    "apps.cms",
    "apps.tournaments",
    "apps.payments",
    "apps.realtime",
    "apps.social",
    "apps.seasons",
    "apps.skins",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    # Required position per Django docs: after SessionMiddleware, before
    # CommonMiddleware. Activates locale from Accept-Language (spec §19:
    # uz/ru/en) — the real mechanism for a stateless JWT API; a per-user
    # DB preference (accounts.User.preferred_language) can't be read here
    # since JWT auth resolves later, inside DRF's request cycle, not
    # Django's middleware layer — see LoginView for where that's honored
    # instead, right after the user is identified.
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

# --- i18n (spec §19: ko'p tillilik uz/ru/en) ---
LANGUAGES = [
    ("uz", "O'zbekcha"),
    ("ru", "Русский"),
    ("en", "English"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- DRF ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticatedOrReadOnly",),
    "DEFAULT_RENDERER_CLASSES": (
        "djangorestframework_camel_case.render.CamelCaseJSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "djangorestframework_camel_case.parser.CamelCaseJSONParser",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "20/minute",
        "user": "100/minute",
        "register": "5/hour",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "JSON_UNDERSCOREIZE": {
        "no_underscore_before_number": True,
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=14),
    "ROTATE_REFRESH_TOKENS": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Syvantra API",
    "DESCRIPTION": "Professional esports platform backend (matchmaking, ELO, clans, tournaments, anti-cheat).",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# --- CORS ---
CORS_ALLOWED_ORIGINS = config("FRONTEND_ORIGIN", default="http://localhost:3000", cast=Csv())
CORS_ALLOW_CREDENTIALS = True

# --- Captcha (hook only, see apps.accounts.captcha) ---
CAPTCHA_ENABLED = config("CAPTCHA_ENABLED", default=False, cast=bool)
CAPTCHA_SECRET_KEY = config("CAPTCHA_SECRET_KEY", default="")

# --- Admin 2FA (see apps.moderation.apps.ModerationConfig.ready) ---
# Off by default for simple nickname+password admin login during
# development; flip to True (and run `manage.py enroll_admin_2fa`) to
# require a confirmed TOTP device for every /control-panel/ login, per
# spec §9 ("2FA admin login uchun MAJBURIY") for a real deployment.
ADMIN_2FA_REQUIRED = config("ADMIN_2FA_REQUIRED", default=False, cast=bool)

# --- Payments (see apps.payments.providers) ---
PAYME_MERCHANT_ID = config("PAYME_MERCHANT_ID", default="")
PAYME_SECRET_KEY = config("PAYME_SECRET_KEY", default="")
CLICK_MERCHANT_ID = config("CLICK_MERCHANT_ID", default="")
CLICK_SECRET_KEY = config("CLICK_SECRET_KEY", default="")

# --- RCON / Live Spectate Bridge (see apps.moderation.rcon) ---
RCON_ENABLED = config("RCON_ENABLED", default=False, cast=bool)
RCON_HOST = config("RCON_HOST", default="")
RCON_PORT = config("RCON_PORT", default=27015, cast=int)
RCON_PASSWORD = config("RCON_PASSWORD", default="")

# --- Matchmaking server assignment (see apps.matchmaking.consumers) ---
# No real server orchestrator exists yet (spec §Bosqich 19 — needs
# Zaadrot.uz integration, explicitly deferred). Until then, every
# match_found event hands out this single fixed address so the client can
# exercise the real steam://connect flow end-to-end against whatever
# server you point it at (a real CS2 listen server, or nothing at all —
# Steam will simply fail to connect, which is expected without one).
GAME_SERVER_HOST = config("GAME_SERVER_HOST", default="127.0.0.1")
GAME_SERVER_PORT = config("GAME_SERVER_PORT", default=27015, cast=int)

# Real matchmaking pools 10 players (spec default). Lower this in your local
# .env (e.g. to 1) to trigger match_found solo while testing the
# steam://connect handoff without needing 9 other queued clients.
MATCHMAKING_QUEUE_SIZE = config("MATCHMAKING_QUEUE_SIZE", default=10, cast=int)

# --- Premium skin changer (see apps.skins) — shared secret the
# CounterStrikeSharp plugin on your own CS2 server sends as the
# X-Skin-Api-Key header. Empty (default) = the loadout endpoint 501s
# rather than silently accepting unauthenticated lookups.
SKIN_LOOKUP_API_KEY = config("SKIN_LOOKUP_API_KEY", default="")

# --- Pre-match anti-cheat gate (see apps.moderation.anticheat) — a
# suspicion_score from ml_service at or above this triggers an automatic
# temporary suspension before match_found is sent out. 60, not some rounder
# number, because it's empirically calibrated against ml_service's actual
# score range: a perfectly average profile scores ~33, a single anomalous
# headshot_pct alone (the only real signal we have today) scores ~45-48,
# and a full textbook cheat signature (every synthetic outlier feature at
# once) tops out around ~67-73 — 75 would never fire at all.
ANTICHEAT_AUTO_CHECK_THRESHOLD = config("ANTICHEAT_AUTO_CHECK_THRESHOLD", default=60, cast=int)

# --- ML microservice ---
ML_SERVICE_URL = config("ML_SERVICE_URL", default="http://localhost:8001")

# --- Object storage placeholder for demo/replay files ---
DEMO_STORAGE_BASE_URL = config("DEMO_STORAGE_BASE_URL", default="http://localhost:9000/syvantra-demos")

# --- Trust score / anti-cheat tuning (doc-driven constants) ---
TRUST_SCORE_REPORT_WEIGHTS = {
    "cheating": -15,
    "toxic_chat": -8,
    "griefing": -6,
    "afk": -5,
    "smurfing": -10,
    "throwing": -8,
}
TRUST_SCORE_ESCALATION_WINDOW_HOURS = 24
TRUST_SCORE_ESCALATION_THRESHOLD = 3

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "syvantra-default-cache",
    }
}

LOGIN_URL = "/control-panel/login/"

ADMIN_URL_PREFIX = "control-panel/"
