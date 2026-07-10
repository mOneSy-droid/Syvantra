from django.db import models

from apps.core.models import TimeStampedModel


class SiteBanner(TimeStampedModel):
    """Hero banner / CMS (spec §15.4.1) — image, optional link, an
    activity window, and manual on/off, so an admin can schedule a
    tournament announcement without touching code."""

    image = models.ImageField(upload_to="banners/")
    title = models.CharField(max_length=128)
    subtitle = models.CharField(max_length=255, blank=True, default="")
    link_url = models.URLField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["display_order", "-created_at"]
        verbose_name = "Hero image"
        verbose_name_plural = "Hero images"

    def __str__(self):
        return self.title


class Sponsor(TimeStampedModel):
    """Homiylar moduli (spec §18) — admin-managed marketing content, same
    shape/cache pattern as SiteBanner. `tier` is purely cosmetic (display
    grouping/ordering weight), not tied to any billing logic.
    """

    class Tier(models.TextChoices):
        TITLE = "title", "Title sponsor"
        GOLD = "gold", "Gold"
        SILVER = "silver", "Silver"
        COMMUNITY = "community", "Community"

    name = models.CharField(max_length=128)
    logo = models.ImageField(upload_to="sponsors/")
    website_url = models.URLField(blank=True, default="")
    tier = models.CharField(max_length=16, choices=Tier.choices, default=Tier.COMMUNITY)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name
