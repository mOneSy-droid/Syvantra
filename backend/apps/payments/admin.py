from django.contrib import admin

from .models import Transaction
from .services import mark_transaction_succeeded


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Finance-group territory (spec §15.3/§15.6) — RBAC scoping is
    handled by apps.moderation.management.commands.seed_groups, which
    grants the Finance group view/change permission on this model only.

    `status` is readonly: editing it directly used to silently skip the
    purpose-specific side effect (granting premium / the battle pass) that
    only apps.payments.services.mark_transaction_succeeded knows how to
    apply. `mark_succeeded` below is the one supported way to confirm a
    payment by hand (e.g. a manual bank transfer for an unconfigured
    provider), and it always goes through that same function.
    """

    list_display = ("id", "user", "provider", "amount", "status", "purpose", "created_at")
    list_filter = ("provider", "status")
    search_fields = ("user__nickname", "external_id", "idempotency_key")
    readonly_fields = ("status", "idempotency_key", "raw_webhook_payload", "created_at", "updated_at")
    actions = ["mark_succeeded"]

    @admin.action(description="Mark selected transactions as succeeded (grants premium/pass)")
    def mark_succeeded(self, request, queryset):
        count = 0
        for transaction in queryset.exclude(status=Transaction.Status.SUCCEEDED):
            mark_transaction_succeeded(transaction)
            count += 1
        self.message_user(request, f"{count} transaction(s) marked succeeded and side effects applied.")
