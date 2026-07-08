from django.conf import settings
from django.db import models


class Report(models.Model):
    """Player-submitted report (spec §Bosqich 6). Creating one immediately
    applies a trust-score weight (see signals.py) and, past a rolling
    threshold, escalates the reported user into the moderation review
    queue — this is anti-cheat *layer one*, ahead of the ML model."""

    class Category(models.TextChoices):
        CHEATING = "cheating", "Cheating"
        TOXIC_CHAT = "toxic_chat", "Toxic chat"
        GRIEFING = "griefing", "Griefing"
        AFK = "afk", "AFK"
        SMURFING = "smurfing", "Smurfing"
        THROWING = "throwing", "Throwing"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reports_filed", on_delete=models.CASCADE
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reports_received", on_delete=models.CASCADE
    )
    match = models.ForeignKey(
        "matches.Match", related_name="reports", null=True, blank=True, on_delete=models.SET_NULL
    )
    category = models.CharField(max_length=16, choices=Category.choices)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    resolved = models.BooleanField(default=False)
    resolution_note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["reported_user", "created_at"])]

    def __str__(self):
        return f"{self.get_category_display()} report on {self.reported_user.nickname}"


class TrustScoreLog(models.Model):
    """Append-only audit trail for every trust_score change — the doc's
    "audit trail baked in from day one" requirement. Never updated, only
    inserted; the running total lives on User.trust_score."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="trust_score_logs", on_delete=models.CASCADE
    )
    delta = models.IntegerField()
    reason = models.CharField(max_length=255)
    resulting_score = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        sign = "+" if self.delta >= 0 else ""
        return f"{self.user.nickname} {sign}{self.delta} ({self.reason})"


class AFKRecord(models.Model):
    """System-detected AFK occurrence in a match (distinct from a manual
    'afk' Report — this is automated, tied to the escalating suspension
    ladder in services.afk_penalty_for_count)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="afk_records", on_delete=models.CASCADE
    )
    match = models.ForeignKey(
        "matches.Match", related_name="afk_records", null=True, blank=True, on_delete=models.SET_NULL
    )
    minutes_afk = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.nickname} AFK {self.minutes_afk}min"
