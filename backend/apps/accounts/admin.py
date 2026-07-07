# User itself is registered with a heavily customized ModelAdmin in
# apps.moderation.admin (search/filters/ban actions/RBAC) — kept there so
# all moderation tooling lives in one place per the spec's admin panel design.
from django.contrib import admin

from .models import Referral


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ("referrer", "referred_user", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("referrer__nickname", "referred_user__nickname")
    readonly_fields = ("created_at",)
