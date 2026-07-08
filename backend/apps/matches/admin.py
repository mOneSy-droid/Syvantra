from django.contrib import admin

from .models import Highlight, Match, MatchParticipant


class MatchParticipantInline(admin.TabularInline):
    model = MatchParticipant
    extra = 0
    fields = ("user", "team", "kills", "deaths", "assists", "headshots", "adr", "elo_before", "elo_after")


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        "id", "map_name", "game_mode", "status", "winner_team",
        "team_a_score", "team_b_score", "started_at", "biggest_comeback",
    )
    list_filter = ("status", "game_mode", "map_name", "biggest_comeback")
    search_fields = ("id", "map_name")
    inlines = [MatchParticipantInline]
    readonly_fields = ("elo_applied", "lowest_winner_win_probability")


@admin.register(Highlight)
class HighlightAdmin(admin.ModelAdmin):
    """Read-only — written exclusively by
    apps.matches.services.detect_highlights_for_match."""

    list_display = ("match", "highlight_type", "user", "description", "created_at")
    list_filter = ("highlight_type",)
    search_fields = ("description", "user__nickname")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
