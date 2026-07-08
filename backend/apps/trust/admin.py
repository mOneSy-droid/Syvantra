from django.contrib import admin

from .models import AFKRecord, Report, TrustScoreLog


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reported_user", "reporter", "category", "resolved", "created_at")
    list_filter = ("category", "resolved")
    search_fields = ("reported_user__nickname", "reporter__nickname")
    readonly_fields = ("reporter", "reported_user", "match", "category", "description", "created_at")


@admin.register(TrustScoreLog)
class TrustScoreLogAdmin(admin.ModelAdmin):
    """Read-only log viewer — trust score changes only ever happen via
    apps.trust.services.adjust_trust_score, never through the admin."""

    list_display = ("user", "delta", "resulting_score", "reason", "created_at")
    search_fields = ("user__nickname", "reason")
    list_filter = ("created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AFKRecord)
class AFKRecordAdmin(admin.ModelAdmin):
    list_display = ("user", "match", "minutes_afk", "created_at")
    search_fields = ("user__nickname",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
