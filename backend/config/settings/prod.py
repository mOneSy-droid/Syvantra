"""
Production settings — requires PostgreSQL + Redis (see docker-compose.yml).
Per the spec doc's scale plan: PgBouncer sits in front of Postgres, and
Redis backs both the Channels layer and the Celery broker.
"""
import dj_database_url

from .base import *  # noqa

DEBUG = False

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL must be set in production (Postgres via PgBouncer).")
if not REDIS_URL:
    raise RuntimeError("REDIS_URL must be set in production.")

DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL]},
    }
}

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TASK_ALWAYS_EAGER = False

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
