from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import BannedNickname, User
from .validators import invalidate_banned_nicknames_cache


@receiver(post_save, sender=User)
def ensure_referral_code(sender, instance, created, **kwargs):
    # referral_code is guaranteed non-blank by User.save(), this signal is a
    # defensive no-op placeholder for future post-registration hooks
    # (welcome email, analytics event, etc.) without cluttering the model.
    pass


@receiver([post_save, post_delete], sender=BannedNickname)
def bust_banned_nicknames_cache(sender, **kwargs):
    invalidate_banned_nicknames_cache()
