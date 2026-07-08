from django.apps import AppConfig


class ModerationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.moderation"
    label = "moderation"

    def ready(self):
        # Spec §9: "2FA admin login uchun MAJBURIY" — but gated behind
        # settings.ADMIN_2FA_REQUIRED (default False) so local/dev admin
        # login is a plain nickname+password form. Flip ADMIN_2FA_REQUIRED=True
        # in .env for a real deployment; django-otp's documented retrofit
        # for an existing admin.site (swap its class) then applies with zero
        # changes to individual admin.py files.
        # Bootstrapping a staff user's first device: `manage.py enroll_admin_2fa <email>`
        # (see apps.accounts.management.commands.enroll_admin_2fa) — without a
        # confirmed device a user can never pass has_permission() once this is
        # enabled, so this command exists specifically to avoid a lockout.
        from django.conf import settings

        if settings.ADMIN_2FA_REQUIRED:
            from django.contrib import admin
            from django_otp.admin import OTPAdminSite

            admin.site.__class__ = OTPAdminSite
