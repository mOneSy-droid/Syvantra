"""
Match-formation logic for the queue (spec: FACEIT-style pre-match
anti-cheat gate + real 2-team roster for map veto). Kept out of
consumers.py so it's plain, synchronous, unit-testable Python — the
consumer only wraps these calls in database_sync_to_async and pushes the
results over WebSocket.
"""
import random
from dataclasses import dataclass

from django.conf import settings

from apps.accounts.models import User
from apps.matches.models import GameServer, Match, MatchParticipant
from apps.moderation import anticheat


def pick_game_server() -> GameServer | None:
    """Picks a random active server from the admin-managed fleet (see
    apps.matches.GameServer). Returns None when no server is marked
    active — callers fall back to settings.GAME_SERVER_HOST/PORT in that
    case, keeping zero-config local/dev setups working."""
    return GameServer.objects.filter(is_active=True).order_by("?").first()


def get_active_party_id(user) -> str | None:
    """Party membership implies an active party — disbanding a party
    deletes its PartyMembership rows outright (see
    apps.social.services.leave_party), so no separate status check is
    needed here."""
    from apps.social.models import PartyMembership

    membership = PartyMembership.objects.filter(user=user).only("party_id").first()
    return str(membership.party_id) if membership else None


def run_anticheat_gate(user_ids: list[str]) -> tuple[list[str], list[str]]:
    """Runs the pre-match anti-cheat check for every queued candidate.
    Returns (cleared_ids, blocked_ids) — blocked candidates are already
    suspended (BanLog + review_queue, see apps.moderation.anticheat) by the
    time this returns, so the caller only needs to notify + disconnect
    them, never re-queue them."""
    cleared, blocked = [], []
    for user_id in user_ids:
        user = User.objects.filter(id=user_id).first()
        if user is None:
            continue
        score = anticheat.run_pre_match_check(user)
        if score is not None and score >= settings.ANTICHEAT_AUTO_CHECK_THRESHOLD:
            anticheat.apply_auto_suspension(user, score)
            blocked.append(user_id)
        else:
            cleared.append(user_id)
    return cleared, blocked


@dataclass
class FormedMatch:
    match: Match
    team_a_ids: list[str]
    team_b_ids: list[str]
    captain_a: User
    captain_b: User


def form_match(
    cleared_user_ids: list[str], game_mode: str, party_groups: dict[str, str] | None = None
) -> FormedMatch:
    """Splits a full, anti-cheat-cleared roster into two teams — random
    split otherwise (no ELO balancing yet, matches the existing 'simple
    pool first' philosophy elsewhere in this app), but party members
    always land on the same team (spec: "party" queues together).
    `party_groups` maps user_id -> party_id (see
    apps.matchmaking.queue_store; solo players are absent from the dict).
    Creates the Match + MatchParticipant rows and picks a captain per team
    (highest ELO) for the map veto."""
    ids = list(cleared_user_ids)
    party_groups = party_groups or {}

    grouped: dict[str, list[str]] = {}
    solo: list[str] = []
    for uid in ids:
        party_id = party_groups.get(uid)
        (grouped.setdefault(party_id, []) if party_id else solo).append(uid)

    units = list(grouped.values()) + [[uid] for uid in solo]
    random.shuffle(units)

    team_a_ids: list[str] = []
    team_b_ids: list[str] = []
    for unit in units:
        # Greedy: each unit (a party's members, or a lone solo player) goes
        # onto whichever team currently has fewer players, keeping every
        # party's members together. A party bigger than half the roster
        # just makes its team bigger — fine at this 10-player MVP scale.
        (team_a_ids if len(team_a_ids) <= len(team_b_ids) else team_b_ids).extend(unit)

    match = Match.objects.create(
        game_mode=game_mode, map_name="", status=Match.Status.PENDING,
        assigned_server=pick_game_server(),
    )

    users_by_id = {str(u.id): u for u in User.objects.filter(id__in=ids)}
    MatchParticipant.objects.bulk_create(
        [MatchParticipant(match=match, user=users_by_id[uid], team=Match.Team.A) for uid in team_a_ids]
        + [MatchParticipant(match=match, user=users_by_id[uid], team=Match.Team.B) for uid in team_b_ids]
    )

    captain_a = max((users_by_id[uid] for uid in team_a_ids), key=lambda u: u.elo_rating)
    captain_b = max((users_by_id[uid] for uid in team_b_ids), key=lambda u: u.elo_rating)

    return FormedMatch(
        match=match, team_a_ids=team_a_ids, team_b_ids=team_b_ids,
        captain_a=captain_a, captain_b=captain_b,
    )


def form_solo_test_match(cleared_user_ids: list[str]) -> Match:
    """Degenerate path for MATCHMAKING_QUEUE_SIZE < 2 (the solo
    steam://connect dev-testing setup) — there's no way to form two teams
    with distinct captains, so this skips the veto entirely: picks a random
    active map immediately and marks the match ready to play. Preserves the
    original direct-handout behavior this project's dev workflow already
    depends on."""
    from apps.maps.models import MapPool

    match = Match.objects.create(
        game_mode="5v5 Competitive", map_name="", status=Match.Status.IN_PROGRESS,
        assigned_server=pick_game_server(),
    )
    users_by_id = {str(u.id): u for u in User.objects.filter(id__in=cleared_user_ids)}
    MatchParticipant.objects.bulk_create(
        [MatchParticipant(match=match, user=user, team=Match.Team.A) for user in users_by_id.values()]
    )

    random_map = MapPool.objects.filter(is_active=True).order_by("?").first()
    match.map_name = random_map.name if random_map else "Mirage"
    match.save(update_fields=["map_name"])
    return match
