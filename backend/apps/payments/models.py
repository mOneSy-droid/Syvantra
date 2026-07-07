from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Transaction(TimeStampedModel):
    """Idempotent by construction (spec §11.2: "to'lov ... amallar ikki
    marta bajarilsa ham natija bir xil bo'lishi"): `idempotency_key` is
    unique, so retried webhook deliveries / duplicate client submissions
    can never double-charge or double-credit."""

    class Provider(models.TextChoices):
        PAYME = "payme", "Payme"
        CLICK = "click", "Click"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="transactions", on_delete=models.CASCADE)
    provider = models.CharField(max_length=16, choices=Provider.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    external_id = models.CharField(max_length=128, blank=True, default="")
    idempotency_key = models.CharField(max_length=128, unique=True)
    purpose = models.CharField(max_length=64, blank=True, default="", help_text="e.g. premium, tournament_entry")
    raw_webhook_payload = models.JSONField(blank=True, default=dict)

    def __str__(self):
        return f"{self.provider}:{self.external_id or self.idempotency_key} ({self.status})"
