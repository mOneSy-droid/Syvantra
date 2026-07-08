"""
Pre-match anti-cheat gate (spec §12/§15: "o'yin boshlanishidan oldin
anti-cheat avtomatik ishga tushishi kerak", FACEIT-style). Called by
apps.matchmaking.consumers right before a formed match would be handed a
server address — never after, so a flagged player is stopped before they
can even get the connect link.

Honest scope: ml_service's /anticheat/score expects a full
PlayerBehaviorVector (headshot_pct, kast, reaction_time_ms,
spray_consistency, aim_angle_delta). We only have real telemetry for
headshot_pct (derivable from MatchParticipant kills/headshots) — the other
three need per-round data from a native anti-cheat client, which is still
explicitly deferred (spec §Bosqich 13+). Until that exists, this uses the
same population-average baseline the ml_service's own synthetic training
data is centered on (kast=70, reaction_time_ms=220, spray_consistency=75,
aim_angle_delta=20 — see ml_service/anticheat/synthetic_data.py) for those
three fields, so only real headshot_pct anomalies can move the score. This
keeps today's signal honest instead of quietly pretending we track more
than we do; swapping in real telemetry later only means changing
_build_behavior_vector, not the gate itself.
"""
import logging

import requests
from django.conf import settings
from django.db.models import Sum

from apps.matches.models import Match, MatchParticipant

from .models import BanLog
from .rcon import get_rcon_service
from .services import create_ban_log

logger = logging.getLogger(__name__)

MIN_COMPLETED_MATCHES = 3  # not enough signal below this — don't punish new accounts
RECENT_MATCH_WINDOW = 20

# Population-average baseline for the fields we have no real telemetry for
# yet (see module docstring) — matches ml_service/anticheat/synthetic_data.py.
_BASELINE_KAST = 70.0
_BASELINE_REACTION_TIME_MS = 220.0
_BASELINE_SPRAY_CONSISTENCY = 75.0
_BASELINE_AIM_ANGLE_DELTA = 20.0

AUTO_BAN_DURATION_HOURS = 24


def _build_behavior_vector(user) -> dict | None:
    participants = (
        MatchParticipant.objects.filter(user=user, match__status=Match.Status.COMPLETED)
        .order_by("-match__started_at")[:RECENT_MATCH_WINDOW]
    )
    total = len(participants)
    if total < MIN_COMPLETED_MATCHES:
        return None

    agg = MatchParticipant.objects.filter(pk__in=[p.pk for p in participants]).aggregate(
        kills=Sum("kills"), headshots=Sum("headshots")
    )
    kills = agg["kills"] or 0
    headshots = agg["headshots"] or 0
    headshot_pct = round(headshots / max(kills, 1) * 100, 1)

    return {
        "headshot_pct": headshot_pct,
        "kast": _BASELINE_KAST,
        "reaction_time_ms": _BASELINE_REACTION_TIME_MS,
        "spray_consistency": _BASELINE_SPRAY_CONSISTENCY,
        "aim_angle_delta": _BASELINE_AIM_ANGLE_DELTA,
    }


def _call_ml_service(vector: dict) -> float | None:
    try:
        response = requests.post(f"{settings.ML_SERVICE_URL}/anticheat/score", json=vector, timeout=1.0)
        response.raise_for_status()
        return float(response.json()["suspicion_score"])
    except (requests.RequestException, KeyError, ValueError):
        logger.warning("ml_service anticheat call failed; treating player as trusted for this check")
        return None


def run_pre_match_check(user) -> float | None:
    """Returns the suspicion_score if a check was run, or None if skipped
    (new account, no signal yet, or the ML service was unreachable — in
    every "None" case the caller should treat the player as trusted; a
    missing/degraded ML sidecar must never itself block a match)."""
    vector = _build_behavior_vector(user)
    if vector is None:
        return None
    return _call_ml_service(vector)


def apply_auto_suspension(user, suspicion_score: float) -> None:
    """The consequence of failing the gate: a temporary account suspension
    (blocks login + matchmaking immediately, via create_ban_log flipping
    is_active=False) plus, only if this account has a linked steam_id, a
    real RCON-level ban so a manual `connect ip:port` in the CS2 console is
    also blocked at the server itself — not just inside our own app."""
    create_ban_log(
        user=user,
        ban_type=BanLog.BanType.TEMPORARY,
        reason=f"Avtomatik anti-cheat: shubha darajasi {suspicion_score:.0f}/100",
        issued_by=None,
        duration_hours=AUTO_BAN_DURATION_HOURS,
    )
    user.review_queue = True
    user.save(update_fields=["review_queue"])

    if user.steam_id:
        try:
            get_rcon_service().ban_player(
                user.steam_id, minutes=AUTO_BAN_DURATION_HOURS * 60, reason="Automated anti-cheat suspension"
            )
        except Exception:
            logger.exception("RCON ban_player failed for user %s", user.pk)
    else:
        logger.info(
            "User %s auto-suspended by anti-cheat but has no steam_id on file — "
            "app-level suspension only, no engine-level RCON ban issued.",
            user.pk,
        )
