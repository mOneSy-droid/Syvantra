from django.contrib import admin

from .models import SiteBanner


@admin.register(SiteBanner)
class SiteBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "display_order", "start_date", "end_date")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active",)
