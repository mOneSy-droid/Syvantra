from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Clan(TimeStampedModel):
    class ClanType(models.TextChoices):
        SCHOOL = "school", "School"
        UNIVERSITY = "university", "University"
        CITY = "city", "City"
        PROFESSIONAL = "professional", "Professional"

    name = models.CharField(max_length=64, unique=True)
    tag = models.CharField(max_length=8, unique=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="owned_clans", on_delete=models.CASCADE)
    clan_type = models.CharField(max_length=16, choices=ClanType.choices, default=ClanType.CITY)
    description = models.TextField(blank=True, default="")
    is_verified = models.BooleanField(
        default=False, help_text="Admin-granted 'professional jamoa' status (doc §15.2)."
    )

    def __str__(self):
        return f"[{self.tag}] {self.name}"

    @property
    def member_count(self):
        return self.memberships.count()

    @property
    def average_elo(self):
        agg = self.memberships.aggregate(avg=models.Avg("user__elo_rating"))
        return round(agg["avg"] or 0)


class ClanMembership(models.Model):
    class Role(models.TextChoices):
        LEADER = "leader", "Leader"
        MEMBER = "member", "Member"

    clan = models.ForeignKey(Clan, related_name="memberships", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="clan_memberships", on_delete=models.CASCADE)
    role = models.CharField(max_length=8, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user"], name="one_clan_per_user"),
        ]

    def __str__(self):
        return f"{self.user.nickname} in {self.clan.tag}"


class ClanJoinRequest(models.Model):
    """Joining a clan now requires the leader's approval — a request is
    created here first, and only accept_request turns it into a real
    ClanMembership. Never delete rows here; a decided request stays as a
    record (mirrors AuditLog-style append-only history elsewhere)."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    clan = models.ForeignKey(Clan, related_name="join_requests", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="clan_join_requests", on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        related_name="clan_join_requests_decided", on_delete=models.SET_NULL,
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["clan", "user"],
                condition=models.Q(status="pending"),
                name="unique_pending_join_request_per_clan_user",
            ),
        ]

    def __str__(self):
        return f"{self.user.nickname} -> {self.clan.tag} ({self.status})"


class ClanChallenge(models.Model):
    """Clan vs clan 5v5 (spec: "klanlar orasida ham 5 ga 5 o'yinlar bo'lishi
    kerak") — one clan's leader challenges another; the opponent's leader
    accepts or declines. Accepting forms a real Match via
    apps.clans.services.form_clan_war_match."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    challenger_clan = models.ForeignKey(Clan, related_name="challenges_sent", on_delete=models.CASCADE)
    opponent_clan = models.ForeignKey(Clan, related_name="challenges_received", on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="clan_challenges_created", on_delete=models.CASCADE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    resulting_match = models.ForeignKey(
        "matches.Match", null=True, blank=True, related_name="+", on_delete=models.SET_NULL
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.challenger_clan.tag} vs {self.opponent_clan.tag} ({self.status})"
