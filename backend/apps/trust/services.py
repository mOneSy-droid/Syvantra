from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import AFKRecord, Report, TrustScoreLog

TRUST_SCORE_MIN = 0
TRUST_SCORE_MAX = 100

# AFK escalating suspension ladder (spec references an escalating table
# without pinning exact numbers in the excerpt available here — this is a
# reasonable, clearly-isolated default so it can be tuned without touching
# call sites). Counts are "occurrences in the trailing 30 days".
AFK_LADDER = {
    1: (None, 0),          # warning only
    2: ("temporary", 1),   # 1 hour
    3: ("temporary", 24),  # 1 day
}
AFK_LADDER_DEFAULT = ("temporary", 168)  # 4th+ offense: 7 days


def adjust_trust_score(user, delta: int, reason: str) -> int:
    old_score = user.trust_score
    new_score = max(TRUST_SCORE_MIN, min(TRUST_SCORE_MAX, old_score + delta))
    actual_delta = new_score - old_score

    user.trust_score = new_score
    user.save(update_fields=["trust_score"])
    TrustScoreLog.objects.create(user=user, delta=actual_delta, reason=reason, resulting_score=new_score)
    return new_score


def check_report_escalation(user) -> bool:
    """24h auto-escalation to review_queue once >= threshold reports land
    on a single user (spec §Bosqich 6)."""
    window_start = timezone.now() - timedelta(hours=settings.TRUST_SCORE_ESCALATION_WINDOW_HOURS)
    recent_count = Report.objects.filter(reported_user=user, created_at__gte=window_start).count()
    if recent_count >= settings.TRUST_SCORE_ESCALATION_THRESHOLD and not user.review_queue:
        user.review_queue = True
        user.save(update_fields=["review_queue"])
        return True
    return False


def afk_penalty_for_count(count: int):
    """Returns (ban_type, duration_hours); ban_type is None for a warning-only offense."""
    return AFK_LADDER.get(count, AFK_LADDER_DEFAULT)


def record_afk(user, match, minutes_afk: int) -> AFKRecord:
    record = AFKRecord.objects.create(user=user, match=match, minutes_afk=minutes_afk)
    adjust_trust_score(user, -5, reason=f"AFK in match #{match.id if match else '?'}")

    window_start = timezone.now() - timedelta(days=30)
    offense_count = AFKRecord.objects.filter(user=user, created_at__gte=window_start).count()
    ban_type, duration_hours = afk_penalty_for_count(offense_count)

    if ban_type:
        from apps.moderation.models import BanLog
        from apps.moderation.services import create_ban_log

        create_ban_log(
            user=user,
            ban_type=BanLog.BanType.TEMPORARY,
            reason=f"AFK penalty ladder: offense #{offense_count} in trailing 30 days",
            duration_hours=duration_hours,
            issued_by=None,
        )
    return record
