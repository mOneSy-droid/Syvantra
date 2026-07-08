from django.conf import settings
from django.db import models


class MapPool(models.Model):
    """Admin-editable map pool (spec: FACEIT-style veto, "region tanlash
    shart emas, faqat 5v5"). Seeded via data migration with CS2's current
    Active Duty pool; toggling is_active controls what a fresh MapVeto
    offers without a code deploy — same pattern as accounts.BannedNickname.
    """

    name = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name


class MapVeto(models.Model):
    """One veto session per Match (spec: two team captains alternate
    banning maps until one remains — FACEIT's real BO1 format). Created
    once a full clean (anti-cheat-cleared) 2-team roster exists; see
    apps.matchmaking.services.form_match / start_veto.
    """

    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    class Turn(models.TextChoices):
        A = "a", "Captain A"
        B = "b", "Captain B"

    match = models.OneToOneField("matches.Match", related_name="map_veto", on_delete=models.CASCADE)
    captain_a = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="map_vetoes_as_captain_a", on_delete=models.CASCADE
    )
    captain_b = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="map_vetoes_as_captain_b", on_delete=models.CASCADE
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    turn = models.CharField(max_length=1, choices=Turn.choices, default=Turn.A)
    picked_map = models.ForeignKey(
        MapPool, null=True, blank=True, related_name="+", on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Veto for match #{self.match_id} ({self.status})"

    @property
    def available_maps(self):
        banned_ids = self.ban_actions.values_list("map_id", flat=True)
        return MapPool.objects.filter(is_active=True).exclude(id__in=banned_ids)


class MapBanAction(models.Model):
    """Append-only ban history for a veto — mirrors the BanLog/AuditLog
    "log every action, never delete" pattern already used elsewhere."""

    veto = models.ForeignKey(MapVeto, related_name="ban_actions", on_delete=models.CASCADE)
    map = models.ForeignKey(MapPool, related_name="+", on_delete=models.CASCADE)
    banned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="map_bans_made", on_delete=models.CASCADE
    )
    order = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["veto", "map"], name="unique_ban_per_veto"),
        ]

    def __str__(self):
        return f"{self.banned_by.nickname} banned {self.map.name} (#{self.order})"
