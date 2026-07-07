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

    def __str__(self):
        return self.title
