"""Clan vs clan 5v5 match formation (spec: "klanlar orasida ham 5 ga 5
o'yinlar bo'lishi kerak"). Mirrors apps.matchmaking.services.form_match's
shape, just seeded from two clan rosters instead of a matchmaking queue.
"""
from apps.matches.models import Match, MatchParticipant
from apps.matchmaking.services import pick_game_server


def form_clan_war_match(clan_a, clan_b) -> Match:
    """v1 scope, stated plainly: there's no live "who's online/ready" clan
    lobby yet, so each side's roster is deterministic — the clan's top 5
    members by ELO — rather than a real-time ready-check. Same honesty
    pattern as apps.matchmaking.services.form_solo_test_match's degenerate
    path. Raises ValueError if either clan has fewer than 5 members."""
    team_a_members = list(clan_a.memberships.select_related("user").order_by("-user__elo_rating")[:5])
    team_b_members = list(clan_b.memberships.select_related("user").order_by("-user__elo_rating")[:5])

    if len(team_a_members) < 5 or len(team_b_members) < 5:
        raise ValueError("Har bir klanda kamida 5 ta a'zo bo'lishi kerak.")

    from apps.maps.models import MapPool

    random_map = MapPool.objects.filter(is_active=True).order_by("?").first()

    match = Match.objects.create(
        game_mode="Clan War 5v5",
        map_name=random_map.name if random_map else "Mirage",
        status=Match.Status.IN_PROGRESS,
        assigned_server=pick_game_server(),
    )
    MatchParticipant.objects.bulk_create(
        [MatchParticipant(match=match, user=m.user, team=Match.Team.A) for m in team_a_members]
        + [MatchParticipant(match=match, user=m.user, team=Match.Team.B) for m in team_b_members]
    )
    return match
