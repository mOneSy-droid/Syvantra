from django.contrib import admin

from apps.moderation.models import AuditLog
from apps.moderation.services import write_audit_log

from .models import Clan, ClanMembership


class ClanMembershipInline(admin.TabularInline):
    model = ClanMembership
    extra = 0


@admin.register(Clan)
class ClanAdmin(admin.ModelAdmin):
    list_display = ("tag", "name", "clan_type", "owner", "member_count", "is_verified", "created_at")
    list_filter = ("clan_type", "is_verified")
    search_fields = ("name", "tag", "owner__nickname")
    inlines = [ClanMembershipInline]
    actions = ["verify_clans", "unverify_clans"]

    @admin.action(description="Mark selected clans as verified (professional jamoa)")
    def verify_clans(self, request, queryset):
        clans = list(queryset)
        queryset.update(is_verified=True)
        for clan in clans:
            write_audit_log(
                actor=request.user, action=AuditLog.Action.UPDATE, obj=clan,
                affected_user=clan.owner, change_message="Verified clan",
            )
        self.message_user(request, f"{len(clans)} clan(s) verified.")

    @admin.action(description="Remove verified status")
    def unverify_clans(self, request, queryset):
        clans = list(queryset)
        queryset.update(is_verified=False)
        for clan in clans:
            write_audit_log(
                actor=request.user, action=AuditLog.Action.UPDATE, obj=clan,
                affected_user=clan.owner, change_message="Unverified clan",
            )
        self.message_user(request, f"{len(clans)} clan(s) unverified.")
