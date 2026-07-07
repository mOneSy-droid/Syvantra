from django.conf import settings
from django.db import models


class BanLog(models.Model):
    """Single source of truth for every punitive action taken against a
    user — warnings, temp bans, permanent bans, hardware bans. APPEND-ONLY
    by design (spec §15.1: "Ban tarixi ... hech qachon o'chirilmaydigan
    log"): no admin delete permission is registered for this model
    anywhere, and it has no `updated_at`/edit-in-place fields.
    """

    class BanType(models.TextChoices):
        WARNING = "warning", "Warning"
        TEMPORARY = "temporary", "Temporary ban"
        PERMANENT = "permanent", "Permanent ban"
        HARDWARE = "hardware", "Hardware ID ban"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="ban_logs", on_delete=models.CASCADE
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="bans_issued", null=True, blank=True,
        on_delete=models.SET_NULL, help_text="Null for system/automated penalties (e.g. AFK ladder).",
    )
    ban_type = models.CharField(max_length=16, choices=BanType.choices)
    reason = models.TextField()
    duration_hours = models.PositiveIntegerField(
        null=True, blank=True, help_text="Only set for temporary bans."
    )
    expires_at = models.DateTimeField(null=True, blank=True)
    hardware_id = models.CharField(max_length=128, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        # No delete permission is ever granted via admin (see ModerationConfig
        # admin registration) — this comment is the enforced intent, the
        # actual enforcement lives in BanLogAdmin.has_delete_permission.

    def __str__(self):
        return f"{self.get_ban_type_display()} -> {self.user.nickname} ({self.created_at:%Y-%m-%d})"


class AuditLog(models.Model):
    """Immutable record of every admin moderation action: who, when, what
    model/object, which user was affected. Custom (not django-reversion) —
    keeps the dependency footprint small and the shape exactly matches the
    spec's "kim, qachon, nima qildi, qaysi foydalanuvchiga" requirement.
    """

    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        DELETE = "delete", "Delete"
        CUSTOM = "custom", "Custom action"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="audit_log_entries", null=True,
        on_delete=models.SET_NULL,
    )
    action = models.CharField(max_length=16, choices=Action.choices)
    model_name = models.CharField(max_length=128)
    object_repr = models.CharField(max_length=255)
    object_id = models.CharField(max_length=64, blank=True, default="")
    affected_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="audit_log_mentions", null=True, blank=True,
        on_delete=models.SET_NULL,
    )
    change_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.actor} {self.action} {self.model_name}#{self.object_id}"


class MatchAnomalyFlag(models.Model):
    """Per-round anomaly metadata (spec §15.8B) — the ML anti-cheat feature
    extraction pipeline writes one row per detected anomalous moment,
    rather than a single aggregate score, so the Investigation Report can
    point an admin at "3-raund, 0:47" directly."""

    match = models.ForeignKey(
        "matches.Match", related_name="anomaly_flags", on_delete=models.CASCADE
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="anomaly_flags", on_delete=models.CASCADE
    )
    round_number = models.PositiveIntegerField()
    timestamp_seconds = models.PositiveIntegerField()
    anomaly_type = models.CharField(max_length=64)
    confidence_score = models.FloatField(help_text="0-100, from the ML anticheat service.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-confidence_score"]

    def __str__(self):
        return f"{self.user.nickname} r{self.round_number}@{self.timestamp_seconds}s ({self.anomaly_type})"
