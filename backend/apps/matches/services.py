from django.core.cache import cache
from django.db.models import F, Sum

from apps.accounts.models import User

from .models import Highlight, Match, MatchParticipant

LEADERBOARD_CACHE_KEY = "leaderboard:top:v1"
LEADERBOARD_CACHE_TTL_SECONDS = 300  # 5 minutes — spec §2.3 materialized-view-style refresh


def compute_user_stats(user: User) -> dict:
    """Aggregates a user's completed-match history into the UserStats shape
    (src/types.ts). Kept out of the User model itself — these are derived
    stats, not stored state, so there's a single source of truth (the
    MatchParticipant rows)."""
    participants = MatchParticipant.objects.filter(user=user, match__status=Match.Status.COMPLETED)
    total = participants.count()

    if total == 0:
        return {
            "elo": user.elo_rating,
            "level": user.level,
            "matches_played": 0,
            "win_rate": 0.0,
            "kd_ratio": 0.0,
            "headshot_pct": 0.0,
            "longest_streak": user.longest_win_streak,
            "trust_score": user.trust_label,
            "rank_name": user.rank_name,
        }

    wins = participants.filter(team=F("match__winner_team")).count()
    agg = participants.aggregate(kills=Sum("kills"), deaths=Sum("deaths"), headshots=Sum("headshots"))
    kills = agg["kills"] or 0
    deaths = agg["deaths"] or 0
    headshots = agg["headshots"] or 0

    return {
        "elo": user.elo_rating,
        "level": user.level,
        "matches_played": total,
        "win_rate": round(wins / total * 100, 1),
        "kd_ratio": round(kills / max(deaths, 1), 2),
        "headshot_pct": round(headshots / max(kills, 1) * 100, 1),
        "longest_streak": user.longest_win_streak,
        "trust_score": user.trust_label,
        "rank_name": user.rank_name,
    }


def get_cached_leaderboard_user_ids() -> list[int]:
    """Returns user ids ordered by ELO desc, cached for
    LEADERBOARD_CACHE_TTL_SECONDS. Standing in for the doc's "materialized
    view, refreshed every 5-10 minutes" strategy without requiring a real
    Postgres materialized view for the dev/SQLite fallback."""
    ids = cache.get(LEADERBOARD_CACHE_KEY)
    if ids is None:
        ids = list(
            User.objects.filter(is_active=True)
            .order_by("-elo_rating", "id")
            .values_list("id", flat=True)
        )
        cache.set(LEADERBOARD_CACHE_KEY, ids, LEADERBOARD_CACHE_TTL_SECONDS)
    return ids


def invalidate_leaderboard_cache():
    cache.delete(LEADERBOARD_CACHE_KEY)


def user_rank(user: User) -> int:
    """1-indexed rank by ELO — cheap enough to compute live (single COUNT)
    rather than relying on the cached ordering, so "my rank" is never stale
    even if the leaderboard page itself is."""
    return User.objects.filter(is_active=True, elo_rating__gt=user.elo_rating).count() + 1


def detect_highlights_for_match(match: Match) -> list[Highlight]:
    """Called once from apps.elo.tasks.apply_match_result right after a
    match's ELO is applied. See Highlight's docstring for what's honestly
    computable today (BIGGEST_COMEBACK, MVP_PERFORMANCE) vs. what needs
    real per-round telemetry that doesn't exist yet (ace/clutch)."""
    from apps.realtime.services import detect_biggest_comeback

    created = []

    if detect_biggest_comeback(match):
        created.append(
            Highlight.objects.create(
                match=match,
                highlight_type=Highlight.HighlightType.BIGGEST_COMEBACK,
                description=(
                    f"Katta qaytish! G'olib jamoa {match.lowest_winner_win_probability * 100:.0f}% "
                    "yutish ehtimoli bilan o'yinni burib yubordi."
                ),
            )
        )

    winners = list(
        match.participants.filter(team=match.winner_team, user__isnull=False).select_related("user")
    )
    if winners:
        # Same composite score as apps.elo.tasks._find_mvp — kept in sync
        # deliberately (both answer "who carried the winning side").
        mvp = max(winners, key=lambda p: p.kills + p.assists * 0.5 - p.deaths * 0.3)
        created.append(
            Highlight.objects.create(
                match=match,
                user=mvp.user,
                highlight_type=Highlight.HighlightType.MVP_PERFORMANCE,
                description=f"{mvp.user.nickname}: {mvp.kills}/{mvp.deaths}/{mvp.assists} — o'yin MVP'si.",
            )
        )

    return created
