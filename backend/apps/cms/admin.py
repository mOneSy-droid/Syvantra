from django.contrib import admin
from django.utils.html import format_html

from .models import SiteBanner, Sponsor


@admin.register(SiteBanner)
class SiteBannerAdmin(admin.ModelAdmin):
    """The player dashboard's hero image pool (spec: "heroimage ... vaqti
    vaqti bilan ozgartirib turishi kerak") — an admin adds as many as they
    like here; the frontend auto-rotates whichever are is_active (and
    inside their start/end window) as a carousel, so "changing it from
    time to time" means toggling is_active / adding a new one, not editing
    code."""

    list_display = ("thumbnail", "title", "is_active", "display_order", "start_date", "end_date")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active",)

    def thumbnail(self, obj):
        if not obj.image:
            return "—"
        return format_html(
            '<img src="{}" style="width:80px;height:45px;object-fit:cover;border:1px solid var(--border-color);" />',
            obj.image.url,
        )

    thumbnail.short_description = "Preview"


@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = ("logo_thumbnail", "name", "tier", "is_active", "display_order")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active", "tier")

    def logo_thumbnail(self, obj):
        if not obj.logo:
            return "—"
        return format_html(
            '<img src="{}" style="width:60px;height:36px;object-fit:contain;border:1px solid var(--border-color);background:var(--darkened-bg);" />',
            obj.logo.url,
        )

    logo_thumbnail.short_description = "Logo"
