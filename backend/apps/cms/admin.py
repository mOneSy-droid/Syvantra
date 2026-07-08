from django.contrib import admin

from .models import SiteBanner, Sponsor


@admin.register(SiteBanner)
class SiteBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "display_order", "start_date", "end_date")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active",)


@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = ("name", "tier", "is_active", "display_order")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active", "tier")
