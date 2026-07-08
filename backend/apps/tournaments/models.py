from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel


class Tournament(TimeStampedModel):
    class TournamentType(models.TextChoices):
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"
        LAN = "lan", "LAN"

    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        OPEN = "open", "Registration open"
        LIVE = "live", "Live"
        FINISHED = "finished", "Finished"
        CANCELLED = "cancelled", "Cancelled"

    title = models.CharField(max_length=128)
    tournament_type = models.CharField(max_length=16, choices=TournamentType.choices, default=TournamentType.WEEKLY)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    entry_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    prize_pool = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    max_teams = models.PositiveIntegerField(default=8)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.UPCOMING)
    sponsors = models.ManyToManyField(
        "cms.Sponsor", related_name="sponsored_tournaments", blank=True,
        help_text="Optional tournament-specific sponsorship, in addition to site-wide sponsors (spec §18).",
    )

    def __str__(self):
        return self.title

    @property
    def registered_count(self):
        return self.registrations.count()


class TournamentRegistration(models.Model):
    tournament = models.ForeignKey(Tournament, related_name="registrations", on_delete=models.CASCADE)
    clan = models.ForeignKey(
        "clans.Clan", related_name="tournament_registrations", null=True, blank=True, on_delete=models.CASCADE
    )
    solo_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="solo_tournament_registrations",
        null=True, blank=True, on_delete=models.CASCADE,
    )
    seed = models.PositiveIntegerField(null=True, blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["seed", "registered_at"]

    def clean(self):
        if bool(self.clan_id) == bool(self.solo_user_id):
            raise ValidationError("Registration must have exactly one of clan or solo_user set.")

    @property
    def display_name(self):
        return self.clan.tag if self.clan_id else self.solo_user.nickname

    def __str__(self):
        return f"{self.display_name} @ {self.tournament.title}"


class BracketMatch(models.Model):
    """Single-elimination bracket node (spec §Bosqich 8). `match` links to
    the actual played Match once it happens; byes resolve immediately with
    no Match at all."""

    tournament = models.ForeignKey(Tournament, related_name="bracket_matches", on_delete=models.CASCADE)
    round_number = models.PositiveIntegerField()
    slot_number = models.PositiveIntegerField(help_text="Position within the round, 0-indexed.")
    team_a = models.ForeignKey(
        TournamentRegistration, related_name="bracket_matches_as_a", null=True, blank=True, on_delete=models.SET_NULL
    )
    team_b = models.ForeignKey(
        TournamentRegistration, related_name="bracket_matches_as_b", null=True, blank=True, on_delete=models.SET_NULL
    )
    match = models.ForeignKey(
        "matches.Match", related_name="bracket_node", null=True, blank=True, on_delete=models.SET_NULL
    )
    winner = models.ForeignKey(
        TournamentRegistration, related_name="bracket_matches_won", null=True, blank=True, on_delete=models.SET_NULL
    )

    class Meta:
        ordering = ["round_number", "slot_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["tournament", "round_number", "slot_number"], name="unique_bracket_slot"
            )
        ]

    def __str__(self):
        return f"{self.tournament.title} R{self.round_number} #{self.slot_number}"
