import logging

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.matches.models import MatchParticipant
from apps.trust.models import AFKRecord, Report, TrustScoreLog

from .models import BanLog, MatchAnomalyFlag
from .rcon import RconError, get_rcon_service
from .services import create_ban_log

logger = logging.getLogger(__name__)


@staff_member_required
def review_queue(request):
    """Report Review Queue (spec §15.1/§9): users escalated by
    apps.trust.services.check_report_escalation or by a high ML
    suspicion_score (apps.moderation.tasks, once wired to real data)."""
    flagged_users = User.objects.filter(review_queue=True).order_by("-id")
    return render(request, "moderation/review_queue.html", {
        "flagged_users": flagged_users,
        "title": "Report Review Queue",
    })


@staff_member_required
def investigation_report(request, user_id):
    """One-page aggregation for a single player (spec §15.8B): recent
    matches + suspicion scores, per-round MatchAnomalyFlag rows, demo file
    links, trust score history, past reports/bans — everything an admin
    needs before deciding, in one place instead of five tabs."""
    target = get_object_or_404(User, pk=user_id)

    if request.method == "POST":
        return _handle_action(request, target)

    recent_participations = (
        MatchParticipant.objects.filter(user=target)
        .select_related("match")
        .order_by("-match__started_at")[:20]
    )
    anomaly_flags = MatchAnomalyFlag.objects.filter(user=target).select_related("match")[:50]
    trust_logs = TrustScoreLog.objects.filter(user=target)[:30]
    reports_received = Report.objects.filter(reported_user=target)[:30]
    ban_logs = BanLog.objects.filter(user=target)
    afk_records = AFKRecord.objects.filter(user=target)[:10]

    context = {
        "title": f"Investigation Report — {target.nickname}",
        "target": target,
        "recent_participations": recent_participations,
        "anomaly_flags": anomaly_flags,
        "trust_logs": trust_logs,
        "reports_received": reports_received,
        "ban_logs": ban_logs,
        "afk_records": afk_records,
        "ban_types": BanLog.BanType.choices,
    }
    return render(request, "moderation/investigation_report.html", context)


def _handle_action(request, target: User):
    action = request.POST.get("action")
    comment = request.POST.get("comment", "").strip()

    if action == "dismiss":
        target.review_queue = False
        target.save(update_fields=["review_queue"])
        messages.success(request, f"{target.nickname} review queue'dan chiqarildi.")
    elif action in dict(BanLog.BanType.choices):
        if not comment:
            messages.error(request, "Sabab (comment) majburiy maydon.")
        else:
            duration_hours = request.POST.get("duration_hours") or None
            create_ban_log(
                user=target,
                ban_type=action,
                reason=comment,
                issued_by=request.user,
                duration_hours=int(duration_hours) if duration_hours else None,
                hardware_id=target.hardware_id or "",
            )
            target.review_queue = False
            target.save(update_fields=["review_queue"])
            messages.success(request, f"{target.get_username()} uchun {action} qo'llandi.")

            # Engine-level enforcement (spec §11: "steam clienti qaytib ulana
            # olmasin") — mirrors apps.moderation.anticheat.apply_auto_suspension
            # so a manual ban from this page is just as real as an automated
            # one, instead of only ever touching our own DB. A warning has no
            # engine-side effect; 0 minutes means permanent for banid.
            if action != BanLog.BanType.WARNING:
                if target.steam_id:
                    minutes = int(duration_hours) * 60 if action == BanLog.BanType.TEMPORARY and duration_hours else 0
                    try:
                        get_rcon_service().ban_player(target.steam_id, minutes=minutes, reason=comment)
                        messages.info(request, f"RCON: {target.nickname} server darajasida ham ban qilindi.")
                    except RconError as exc:
                        logger.exception("RCON ban_player failed for user %s", target.pk)
                        messages.warning(request, f"Ban bazaga yozildi, lekin RCON xatosi: {exc}")
                else:
                    messages.info(
                        request,
                        f"{target.nickname}da steam_id yo'q — faqat ilova darajasida ban qo'llandi.",
                    )
    else:
        messages.error(request, "Noma'lum amal.")

    return redirect(reverse("moderation:investigation-report", kwargs={"user_id": target.id}))


@staff_member_required
def live_monitoring(request):
    """Live Monitoring dashboard (spec §15.8A) — in-progress matches with
    live suspicion scores. The RCON bridge itself is mocked (no CS2 server
    reachable here); this proves out the full admin-side flow so a real
    SourceMod plugin can be dropped in later without touching this view.
    """
    from apps.matches.models import Match

    in_progress = Match.objects.filter(status=Match.Status.IN_PROGRESS).prefetch_related(
        "participants", "participants__user"
    )
    return render(request, "moderation/live_monitoring.html", {
        "title": "Live Monitoring",
        "matches": in_progress,
    })


@staff_member_required
def spectate_player(request, match_id, user_id):
    if request.method != "POST":
        return redirect(reverse("moderation:live-monitoring"))

    target = get_object_or_404(User, pk=user_id)
    service = get_rcon_service()
    try:
        result = service.spectate_player(steam_id=target.hardware_id or str(target.id))
        connect_link = service.connect_link(host="127.0.0.1", port=27015)
        messages.success(
            request,
            f"Spectate buyrug'i yuborildi ({target.nickname}). "
            f"Ulanish havolasi: {connect_link} | RCON javobi: {result}",
        )
    except RconError as exc:
        messages.error(request, f"RCON xatosi: {exc}")

    return redirect(reverse("moderation:live-monitoring"))
