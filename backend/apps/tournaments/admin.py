from django.contrib import admin, messages

from .models import BracketMatch, Tournament, TournamentRegistration
from .services import generate_single_elimination_bracket


class TournamentRegistrationInline(admin.TabularInline):
    model = TournamentRegistration
    extra = 0


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = ("title", "tournament_type", "status", "start_date", "registered_count", "prize_pool")
    list_filter = ("tournament_type", "status")
    search_fields = ("title",)
    inlines = [TournamentRegistrationInline]
    actions = ["generate_bracket"]
    filter_horizontal = ("sponsors",)

    @admin.action(description="Generate single-elimination bracket from current registrations")
    def generate_bracket(self, request, queryset):
        for tournament in queryset:
            try:
                matches = generate_single_elimination_bracket(tournament)
                self.message_user(
                    request,
                    f'"{tournament.title}": bracket generated ({len(matches)} nodes).',
                    level=messages.SUCCESS,
                )
            except ValueError as exc:
                self.message_user(request, f'"{tournament.title}": {exc}', level=messages.ERROR)


@admin.register(BracketMatch)
class BracketMatchAdmin(admin.ModelAdmin):
    """Doc §15.2: "bracket'ni qo'lda tuzatish (texnik nosozlik yuz
    bersa)" — plain ModelAdmin editing covers manual correction."""

    list_display = ("tournament", "round_number", "slot_number", "team_a", "team_b", "winner")
    list_filter = ("tournament", "round_number")
