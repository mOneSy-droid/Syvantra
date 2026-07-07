from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Match(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Team(models.TextChoices):
        A = "A", "Team A"
        B = "B", "Team B"

    game_mode = models.CharField(max_length=64, default="5v5 Competitive")
    map_name = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    winner_team = models.CharField(max_length=1, choices=Team.choices, null=True, blank=True)
    team_a_score = models.PositiveIntegerField(default=0)
    team_b_score = models.PositiveIntegerField(default=0)

    elo_applied = models.BooleanField(default=False)

    # Anti-cheat / investigation (doc §15.8B) — link to the stored demo file
    # (MinIO/S3-backed in prod; this is just the reference URL).
    demo_file_url = models.URLField(blank=True, default="")

    # Win-probability "biggest comeback" detector (doc §13.5) flips this.
    biggest_comeback = models.BooleanField(default=False)
    lowest_winner_win_probability = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at", "-id"]
        indexes = [models.Index(fields=["status"])]

    def __str__(self):
        return f"Match #{self.pk} ({self.map_name})"

    @property
    def duration_minutes(self):
        if self.started_at and self.ended_at:
            return int((self.ended_at - self.started_at).total_seconds() // 60)
        return None


class MatchParticipant(models.Model):
    match = models.ForeignKey(Match, related_name="participants", on_delete=models.CASCADE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="match_participations",
        null=True, blank=True, on_delete=models.SET_NULL,
    )
    team = models.CharField(max_length=1, choices=Match.Team.choices)

    kills = models.PositiveIntegerField(default=0)
    deaths = models.PositiveIntegerField(default=0)
    assists = models.PositiveIntegerField(default=0)
    headshots = models.PositiveIntegerField(default=0)
    adr = models.FloatField(default=0.0)

    elo_before = models.IntegerField(null=True, blank=True)
    elo_after = models.IntegerField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["match", "team"])]
        constraints = [
            models.UniqueConstraint(fields=["match", "user"], name="unique_participant_per_match"),
        ]

    def __str__(self):
        who = self.user.nickname if self.user else "bot"
        return f"{who} @ match #{self.match_id} (team {self.team})"

    @property
    def kd(self):
        return round(self.kills / max(self.deaths, 1), 2)
