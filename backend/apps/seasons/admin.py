from django.contrib import admin

from .models import Season, SeasonTier, UserSeasonProgress


class SeasonTierInline(admin.TabularInline):
    model = SeasonTier
    extra = 1


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_active")
    list_filter = ("is_active",)
    inlines = [SeasonTierInline]


@admin.register(UserSeasonProgress)
class UserSeasonProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "season", "xp", "current_tier", "has_premium_pass")
    list_filter = ("season", "has_premium_pass")
    search_fields = ("user__nickname",)
