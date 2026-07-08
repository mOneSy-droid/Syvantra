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
