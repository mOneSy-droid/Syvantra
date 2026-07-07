from django.apps import AppConfig


class TrustConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.trust"
    label = "trust"

    def ready(self):
        from . import signals  # noqa: F401
