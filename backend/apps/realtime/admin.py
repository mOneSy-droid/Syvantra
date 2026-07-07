from django.contrib import admin

from .models import WinProbabilitySnapshot


@admin.register(WinProbabilitySnapshot)
class WinProbabilitySnapshotAdmin(admin.ModelAdmin):
    list_display = ("match", "round_number", "team_a_probability", "created_at")
    search_fields = ("match__id",)
