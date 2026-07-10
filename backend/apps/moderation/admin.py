from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from apps.accounts.models import User

from .models import AuditLog, BanLog, MatchAnomalyFlag
from .services import write_audit_log


class TrustTierFilter(admin.SimpleListFilter):
    title = "trust tier"
    parameter_name = "trust_tier"

    def lookups(self, request, model_admin):
        return [
            ("trusted", "Trusted (80-100)"),
            ("normal", "Normal (50-79)"),
            ("restricted", "Restricted queue (20-49)"),
            ("shadow", "Shadow queue (1-19)"),
            ("banned", "Ban (0)"),
        ]

    def queryset(self, request, queryset):
        ranges = {
            "trusted": (80, 100), "normal": (50, 79),
            "restricted": (20, 49), "shadow": (1, 19), "banned": (0, 0),
        }
        bounds = ranges.get(self.value())
        if bounds:
            return queryset.filter(trust_score__gte=bounds[0], trust_score__lte=bounds[1])
        return queryset


class BanStateFilter(admin.SimpleListFilter):
    title = "ban state"
    parameter_name = "ban_state"

    def lookups(self, request, model_admin):
        return [("active", "Active"), ("banned", "Banned (is_active=False)")]

    def queryset(self, request, queryset):
        if self.value() == "active":
            return queryset.filter(is_active=True)
        if self.value() == "banned":
            return queryset.filter(is_active=False)
        return queryset


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Search/filter surface for anti-cheat moderation (spec §15.1). Ban
    actions themselves live on the Investigation Report page (one form,
    reused for both the review queue and ad-hoc lookups) rather than
    duplicated as separate admin bulk-actions.

    Deliberately a plain ModelAdmin, not django.contrib.auth.admin.UserAdmin
    — that base class assumes a `username`-based UserCreationForm, which
    doesn't fit our email-based custom User. Password is excluded entirely:
    staff don't set/see player passwords here (players self-register via
    the API); superusers are provisioned via `createsuperuser`.
    """

    ordering = ["-date_joined"]
    list_display = (
        "nickname", "email", "elo_rating", "trust_score", "review_queue",
        "is_online", "is_active", "is_staff", "investigate_link",
    )
    list_filter = (BanStateFilter, TrustTierFilter, "review_queue", "is_premium", "is_online", "is_staff", "preferred_language")
    search_fields = ("nickname", "email", "hardware_id", "steam_id")
    exclude = ("password",)
    readonly_fields = ("date_joined", "last_login", "referral_code")
    filter_horizontal = ("groups", "user_permissions")
    actions = ["grant_premium", "revoke_premium"]
    fieldsets = (
        (None, {"fields": ("email",)}),
        ("Profile", {"fields": ("nickname", "country", "avatar_url", "hardware_id", "steam_id", "preferred_language", "referral_code")}),
        ("Standing", {"fields": ("elo_rating", "trust_score", "review_queue", "is_premium", "is_online", "win_streak", "longest_win_streak", "matches_played")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )

    def investigate_link(self, obj):
        url = reverse("moderation:investigation-report", kwargs={"user_id": obj.id})
        return format_html('<a href="{}">Investigate</a>', url)

    investigate_link.short_description = "Investigation"

    @admin.action(description="Grant premium status to selected users")
    def grant_premium(self, request, queryset):
        users = list(queryset)
        queryset.update(is_premium=True)
        for user in users:
            write_audit_log(
                actor=request.user, action=AuditLog.Action.UPDATE, obj=user,
                affected_user=user, change_message="Granted premium status",
            )
        self.message_user(request, f"{len(users)} user(s) granted premium status.")

    @admin.action(description="Revoke premium status from selected users")
    def revoke_premium(self, request, queryset):
        users = list(queryset)
        queryset.update(is_premium=False)
        for user in users:
            write_audit_log(
                actor=request.user, action=AuditLog.Action.UPDATE, obj=user,
                affected_user=user, change_message="Revoked premium status",
            )
        self.message_user(request, f"{len(users)} user(s) had premium status revoked.")


@admin.register(BanLog)
class BanLogAdmin(admin.ModelAdmin):
    """Append-only: no delete permission is ever granted (spec §15.1 "hech
    qachon o'chirilmaydigan log"). Creation happens exclusively through
    apps.moderation.services.create_ban_log (admin actions on the
    Investigation Report page, or automated systems like the AFK ladder)."""

    list_display = ("user", "ban_type", "reason", "issued_by", "expires_at", "created_at")
    list_filter = ("ban_type",)
    search_fields = ("user__nickname", "hardware_id")
    readonly_fields = [f.name for f in BanLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """SuperAdmin-only (spec §15.6) — every admin moderation action shows
    up here, immutably, specifically so staff cannot quietly cover for
    each other (e.g. un-banning a friend without a trace)."""

    list_display = ("created_at", "actor", "action", "model_name", "object_repr", "affected_user")
    list_filter = ("action", "model_name")
    search_fields = ("actor__nickname", "affected_user__nickname", "object_repr")
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MatchAnomalyFlag)
class MatchAnomalyFlagAdmin(admin.ModelAdmin):
    list_display = ("user", "match", "round_number", "timestamp_seconds", "anomaly_type", "confidence_score")
    list_filter = ("anomaly_type",)
    search_fields = ("user__nickname",)

    def has_add_permission(self, request):
        return False  # written exclusively by the ML feature-extraction pipeline

    def has_change_permission(self, request, obj=None):
        return False
