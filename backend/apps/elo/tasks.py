import logging

from celery import shared_task
from django.db import transaction

from .calculator import compute_elo, k_factor_for

logger = logging.getLogger(__name__)


@shared_task(name="elo.apply_match_result")
def apply_match_result(match_id: int) -> dict:
    """Reads a completed match's participants, computes ELO deltas for every
    player via the pure calculator, and persists elo_before/after + the
    user's live elo_rating/win streak. Kept as a Celery task (async, per
    spec §Bosqich 5) so the API request that reports match results doesn't
    block on rating math.
    """
    from apps.matches.models import Match, MatchParticipant

    with transaction.atomic():
        match = Match.objects.select_for_update().get(id=match_id)
        if match.status != Match.Status.COMPLETED:
            logger.warning("apply_match_result called on non-completed match %s", match_id)
            return {"applied": False, "reason": "match not completed"}
        if match.elo_applied:
            return {"applied": False, "reason": "already applied"}

        participants = list(
            match.participants.select_related("user").select_for_update()
        )
        winners = [p for p in participants if p.team == match.winner_team and p.user_id]
        losers = [p for p in participants if p.team != match.winner_team and p.user_id]

        if not winners or not losers:
            match.elo_applied = True
            match.save(update_fields=["elo_applied"])
            return {"applied": False, "reason": "no registered players on one side"}

        winner_avg_elo = sum(p.user.elo_rating for p in winners) / len(winners)
        loser_avg_elo = sum(p.user.elo_rating for p in losers) / len(losers)

        mvp_participant_id = _find_mvp(winners)

        for p in winners:
            user = p.user
            k = k_factor_for(user.matches_played)
            result = compute_elo(
                winner_elo=user.elo_rating,
                loser_elo=loser_avg_elo,
                winner_k=k,
                loser_k=k,
                winner_is_mvp=(p.id == mvp_participant_id),
                winner_win_streak=user.win_streak,
            )
            p.elo_before = user.elo_rating
            user.elo_rating = max(user.elo_rating + result.winner_delta, 0)
            p.elo_after = user.elo_rating
            user.win_streak += 1
            user.longest_win_streak = max(user.longest_win_streak, user.win_streak)
            user.matches_played += 1
            p.save(update_fields=["elo_before", "elo_after"])
            user.save(update_fields=["elo_rating", "win_streak", "longest_win_streak", "matches_played"])

        for p in losers:
            user = p.user
            k = k_factor_for(user.matches_played)
            result = compute_elo(
                winner_elo=winner_avg_elo,
                loser_elo=user.elo_rating,
                winner_k=k,
                loser_k=k,
            )
            p.elo_before = user.elo_rating
            user.elo_rating = max(user.elo_rating + result.loser_delta, 0)
            p.elo_after = user.elo_rating
            user.win_streak = 0
            user.matches_played += 1
            p.save(update_fields=["elo_before", "elo_after"])
            user.save(update_fields=["elo_rating", "win_streak", "matches_played"])

        match.elo_applied = True
        match.save(update_fields=["elo_applied"])

        from apps.matches.services import detect_highlights_for_match

        detect_highlights_for_match(match)

        from apps.seasons.services import award_match_xp, get_active_season

        season = get_active_season()
        if season is not None:
            for p in winners:
                award_match_xp(p.user, season, won=True)
            for p in losers:
                award_match_xp(p.user, season, won=False)

    return {"applied": True, "match_id": match_id}


def _find_mvp(winners):
    """MVP = highest (kills + assists*0.5 - deaths*0.3) on the winning team."""
    if not winners:
        return None
    best = max(winners, key=lambda p: p.kills + p.assists * 0.5 - p.deaths * 0.3)
    return best.id
