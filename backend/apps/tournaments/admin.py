from django.contrib import admin

from .models import BracketMatch, Tournament, TournamentRegistration


class TournamentRegistrationInline(admin.TabularInline):
    model = TournamentRegistration
    extra = 0


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = ("title", "tournament_type", "status", "start_date", "registered_count", "prize_pool")
    list_filter = ("tournament_type", "status")
    search_fields = ("title",)
    inlines = [TournamentRegistrationInline]


@admin.register(BracketMatch)
class BracketMatchAdmin(admin.ModelAdmin):
    """Doc §15.2: "bracket'ni qo'lda tuzatish (texnik nosozlik yuz
    bersa)" — plain ModelAdmin editing covers manual correction."""

    list_display = ("tournament", "round_number", "slot_number", "team_a", "team_b", "winner")
    list_filter = ("tournament", "round_number")
