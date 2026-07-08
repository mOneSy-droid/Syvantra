from django.apps import AppConfig


class ModerationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.moderation"
    label = "moderation"

    def ready(self):
        # Spec §9: "2FA admin login uchun MAJBURIY". django-otp's documented
        # retrofit for an existing admin.site: swap its class so every
        # already-registered ModelAdmin (across all apps) inherits the OTP
        # requirement, with zero changes to individual admin.py files.
        # Bootstrapping a staff user's first device: `manage.py enroll_admin_2fa <email>`
        # (see apps.accounts.management.commands.enroll_admin_2fa) — without a
        # confirmed device a user can never pass has_permission() here, so this
        # command exists specifically to avoid a lockout on first setup.
        from django.contrib import admin
        from django_otp.admin import OTPAdminSite

        admin.site.__class__ = OTPAdminSite
