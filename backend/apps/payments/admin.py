from django.contrib import admin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Finance-group territory (spec §15.3/§15.6) — RBAC scoping is
    handled by apps.moderation.management.commands.seed_groups, which
    grants the Finance group view/change permission on this model only."""

    list_display = ("id", "user", "provider", "amount", "status", "purpose", "created_at")
    list_filter = ("provider", "status")
    search_fields = ("user__nickname", "external_id", "idempotency_key")
    readonly_fields = ("idempotency_key", "raw_webhook_payload", "created_at", "updated_at")
