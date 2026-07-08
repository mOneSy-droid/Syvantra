# User itself is registered with a heavily customized ModelAdmin in
# apps.moderation.admin (search/filters/ban actions/RBAC) — kept there so
# all moderation tooling lives in one place per the spec's admin panel design.
from django.contrib import admin

from .models import BannedNickname, Referral


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ("referrer", "referred_user", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("referrer__nickname", "referred_user__nickname")
    readonly_fields = ("created_at",)


@admin.register(BannedNickname)
class BannedNicknameAdmin(admin.ModelAdmin):
    """Spec §15.4: moderators add/remove banned words here; takes effect
    immediately (cache is busted by apps.accounts.signals on every save/
    delete — no code deploy needed)."""

    list_display = ("word", "added_by", "created_at")
    search_fields = ("word",)
    readonly_fields = ("added_by", "created_at")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.added_by = request.user
        super().save_model(request, obj, form, change)
