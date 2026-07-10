from django.contrib import admin

from apps.moderation.models import AuditLog
from apps.moderation.services import write_audit_log

from .models import Clan, ClanChallenge, ClanJoinRequest, ClanMembership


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


@admin.register(ClanJoinRequest)
class ClanJoinRequestAdmin(admin.ModelAdmin):
    """Read-only — decided exclusively through the leader accept/reject
    API (apps.clans.views.ClanJoinRequestViewSet), not admin edits."""

    list_display = ("user", "clan", "status", "created_at", "decided_at", "decided_by")
    list_filter = ("status",)
    search_fields = ("user__nickname", "clan__tag", "clan__name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(ClanChallenge)
class ClanChallengeAdmin(admin.ModelAdmin):
    """Read-only — decided exclusively through the opponent leader's
    accept/decline API (apps.clans.views.ClanChallengeViewSet)."""

    list_display = ("challenger_clan", "opponent_clan", "status", "created_at", "decided_at", "resulting_match")
    list_filter = ("status",)
    search_fields = ("challenger_clan__tag", "opponent_clan__tag")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
