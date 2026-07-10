from django.contrib import admin

from .models import GameServer, Highlight, Match, MatchParticipant


class MatchParticipantInline(admin.TabularInline):
    model = MatchParticipant
    extra = 0
    fields = ("user", "team", "kills", "deaths", "assists", "headshots", "adr", "elo_before", "elo_after")


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        "id", "map_name", "game_mode", "status", "winner_team",
        "team_a_score", "team_b_score", "started_at", "biggest_comeback", "assigned_server",
    )
    list_filter = ("status", "game_mode", "map_name", "biggest_comeback")
    search_fields = ("id", "map_name")
    inlines = [MatchParticipantInline]
    readonly_fields = ("elo_applied", "lowest_winner_win_probability")


@admin.register(GameServer)
class GameServerAdmin(admin.ModelAdmin):
    """Full CRUD for the CS2 server fleet (spec: "server qo'shish") — an
    admin can add/retire servers here with zero deploy; matchmaking picks
    a random active one per match (see
    apps.matchmaking.services.pick_game_server)."""

    list_display = ("name", "host", "port", "region", "capacity", "is_active")
    list_editable = ("is_active",)
    list_filter = ("region", "is_active")
    search_fields = ("name", "host")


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
