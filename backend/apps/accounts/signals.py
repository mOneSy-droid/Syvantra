from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User


@receiver(post_save, sender=User)
def ensure_referral_code(sender, instance, created, **kwargs):
    # referral_code is guaranteed non-blank by User.save(), this signal is a
    # defensive no-op placeholder for future post-registration hooks
    # (welcome email, analytics event, etc.) without cluttering the model.
    pass
