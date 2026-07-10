from django.utils import timezone


class SyvantraAdminMixin:
    """Dashboard mixin for the stock Django admin index (spec: "admin
    panelni juda kuchli qil" — server/ban/premium/user-check management
    all in one place). The vanilla app-list index has no at-a-glance
    signal and no links to the moderation tool pages (review-queue /
    investigation-report / live-monitoring), which otherwise only exist at
    hand-typed URLs. Applied via a dynamic class swap in
    apps.moderation.apps.ModerationConfig.ready() — the same technique
    already used there for OTPAdminSite, so this composes with 2FA being
    on or off without any duplication.
    """

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["syvantra_stats"] = self._build_stats()
        return super().index(request, extra_context)

    def _build_stats(self):
        from apps.accounts.models import User
        from apps.matches.models import GameServer, Match
        from apps.payments.models import Transaction
        from apps.trust.models import Report

        from .models import BanLog

        today = timezone.now().date()
        return {
            "total_users": User.objects.count(),
            "online_users": User.objects.filter(is_online=True).count(),
            "review_queue": User.objects.filter(review_queue=True).count(),
            "pending_reports": Report.objects.filter(resolved=False).count(),
            "pending_transactions": Transaction.objects.filter(status=Transaction.Status.PENDING).count(),
            "live_matches": Match.objects.filter(status=Match.Status.IN_PROGRESS).count(),
            "active_servers": GameServer.objects.filter(is_active=True).count(),
            "bans_today": BanLog.objects.filter(created_at__date=today).count(),
        }
