from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Report
from .services import adjust_trust_score, check_report_escalation


@receiver(post_save, sender=Report)
def on_report_created(sender, instance: Report, created, **kwargs):
    if not created:
        return

    weight = settings.TRUST_SCORE_REPORT_WEIGHTS.get(instance.category, 0)
    if weight:
        adjust_trust_score(
            instance.reported_user, weight, reason=f"Report #{instance.pk}: {instance.category}"
        )

    check_report_escalation(instance.reported_user)
