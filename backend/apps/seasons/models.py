from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Season(TimeStampedModel):
    """Season Pass / Battle Pass (spec §17). Only one season is expected
    to be `is_active` at a time — enforced by convention (admin toggles it
    manually), not a DB constraint, matching how SiteBanner's `is_active`
    already works.
    """

    name = models.CharField(max_length=64)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class SeasonTier(models.Model):
    season = models.ForeignKey(Season, related_name="tiers", on_delete=models.CASCADE)
    tier_number = models.PositiveIntegerField()
    xp_required = models.PositiveIntegerField()
    free_reward_description = models.CharField(max_length=255, blank=True, default="")
    premium_reward_description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["tier_number"]
        constraints = [
            models.UniqueConstraint(fields=["season", "tier_number"], name="unique_tier_per_season"),
        ]

    def __str__(self):
        return f"{self.season.name} — tier {self.tier_number}"


class UserSeasonProgress(models.Model):
    season = models.ForeignKey(Season, related_name="progress_entries", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="season_progress", on_delete=models.CASCADE)
    xp = models.PositiveIntegerField(default=0)
    has_premium_pass = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["season", "user"], name="unique_progress_per_user_per_season"),
        ]

    def __str__(self):
        return f"{self.user.nickname} — {self.season.name} ({self.xp} XP)"

    @property
    def current_tier(self) -> int:
        """Computed from xp against SeasonTier thresholds — not stored
        redundant state, so it's never out of sync with the tier table."""
        qualifying = self.season.tiers.filter(xp_required__lte=self.xp).order_by("-tier_number").first()
        return qualifying.tier_number if qualifying else 0
