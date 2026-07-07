from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import SiteBanner
from .services import invalidate_banner_cache


@receiver([post_save, post_delete], sender=SiteBanner)
def bust_banner_cache(sender, **kwargs):
    invalidate_banner_cache()
