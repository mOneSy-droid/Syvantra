import logging

import requests
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings

from .models import WinProbabilitySnapshot

logger = logging.getLogger(__name__)

COMEBACK_THRESHOLD = 0.30  # winner's probability dipped below 30% at some point


def fetch_win_probability(round_state: dict) -> float:
    """Calls the FastAPI ml_service (spec §12.5/§13.3). round_state carries
    elo_diff, players_alive_a/b, economy state, etc. — see
    ml_service/win_probability for the exact contract. Fails soft (returns
    0.5) if the ML service is unreachable, since a missing spectator stat
    must never break the match itself."""
    try:
        response = requests.post(
            f"{settings.ML_SERVICE_URL}/win-probability/predict", json=round_state, timeout=0.5
        )
        response.raise_for_status()
        return float(response.json()["team_a_probability"])
    except (requests.RequestException, KeyError, ValueError):
        logger.warning("ml_service win-probability call failed; defaulting to 0.5")
        return 0.5


def push_win_probability(match, round_number: int, round_state: dict) -> float:
    team_a_probability = fetch_win_probability(round_state)

    WinProbabilitySnapshot.objects.create(
        match=match, round_number=round_number, team_a_probability=team_a_probability
    )

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"spectate_match_{match.id}",
        {
            "type": "win.probability.update",
            "round_number": round_number,
            "team_a_probability": team_a_probability,
        },
    )
    return team_a_probability


def detect_biggest_comeback(match) -> bool:
    """Run once a match completes (spec §13.5): find the eventual winner's
    lowest recorded win probability during the match. If it dipped below
    COMEBACK_THRESHOLD, flag the match for highlight/content purposes."""
    if not match.winner_team:
        return False

    snapshots = list(match.win_probability_snapshots.all())
    if not snapshots:
        return False

    if match.winner_team == match.Team.A:
        winner_probs = [s.team_a_probability for s in snapshots]
    else:
        winner_probs = [1 - s.team_a_probability for s in snapshots]

    lowest = min(winner_probs)
    match.lowest_winner_win_probability = lowest
    match.biggest_comeback = lowest < COMEBACK_THRESHOLD
    match.save(update_fields=["lowest_winner_win_probability", "biggest_comeback"])
    return match.biggest_comeback
