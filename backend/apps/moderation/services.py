from datetime import timedelta

from django.utils import timezone

from .models import AuditLog, BanLog


def create_ban_log(
    *, user, ban_type: str, reason: str, issued_by=None, duration_hours=None, hardware_id=""
) -> BanLog:
    """The single place that creates BanLog rows and applies their effect
    to the User. Called both from admin actions (issued_by=staff member)
    and automated systems like the AFK penalty ladder (issued_by=None).
    """
    expires_at = None
    if ban_type == BanLog.BanType.TEMPORARY and duration_hours:
        expires_at = timezone.now() + timedelta(hours=duration_hours)

    ban = BanLog.objects.create(
        user=user,
        issued_by=issued_by,
        ban_type=ban_type,
        reason=reason,
        duration_hours=duration_hours,
        expires_at=expires_at,
        hardware_id=hardware_id or (user.hardware_id or ""),
    )

    if ban_type in (BanLog.BanType.TEMPORARY, BanLog.BanType.PERMANENT, BanLog.BanType.HARDWARE):
        user.is_active = False
        user.save(update_fields=["is_active"])

    write_audit_log(
        actor=issued_by,
        action=AuditLog.Action.CUSTOM,
        obj=ban,
        affected_user=user,
        change_message=f"{ban.get_ban_type_display()}: {reason}",
    )
    return ban


def lift_expired_temporary_bans() -> int:
    """Reactivates users whose temporary ban has expired. Intended to be
    called periodically (Celery beat in production); safe to call from a
    management command in dev."""
    now = timezone.now()
    expired_user_ids = list(
        BanLog.objects.filter(
            ban_type=BanLog.BanType.TEMPORARY, expires_at__lte=now
        ).values_list("user_id", flat=True)
    )
    if not expired_user_ids:
        return 0

    from apps.accounts.models import User

    reactivated = 0
    for user in User.objects.filter(id__in=expired_user_ids, is_active=False):
        still_active_ban = BanLog.objects.filter(
            user=user
        ).exclude(ban_type=BanLog.BanType.TEMPORARY).exists() or BanLog.objects.filter(
            user=user, ban_type=BanLog.BanType.TEMPORARY, expires_at__gt=now
        ).exists()
        if not still_active_ban:
            user.is_active = True
            user.save(update_fields=["is_active"])
            reactivated += 1
    return reactivated


def write_audit_log(*, actor, action: str, obj, affected_user=None, change_message: str = "") -> AuditLog:
    return AuditLog.objects.create(
        actor=actor if (actor and getattr(actor, "pk", None)) else None,
        action=action,
        model_name=obj.__class__.__name__,
        object_repr=str(obj)[:255],
        object_id=str(getattr(obj, "pk", "")),
        affected_user=affected_user,
        change_message=change_message,
    )
