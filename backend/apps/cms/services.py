from django.core.cache import cache
from django.utils import timezone

CACHE_KEY = "cms:banners:active:v1"
CACHE_TTL_SECONDS = 300  # spec §15.4.1: "5 daqiqalik TTL"

SPONSOR_CACHE_KEY = "cms:sponsors:active:v1"


def get_active_banners_payload() -> list[dict]:
    payload = cache.get(CACHE_KEY)
    if payload is not None:
        return payload

    from django.db.models import Q

    from .models import SiteBanner
    from .serializers import SiteBannerSerializer

    now = timezone.now()
    # start_date/end_date are optional — unset means "always in window".
    banners = SiteBanner.objects.filter(is_active=True).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=now)
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=now)
    ).order_by("display_order")

    payload = SiteBannerSerializer(banners, many=True).data
    cache.set(CACHE_KEY, payload, CACHE_TTL_SECONDS)
    return payload


def invalidate_banner_cache():
    cache.delete(CACHE_KEY)


def get_active_sponsors_payload() -> list[dict]:
    payload = cache.get(SPONSOR_CACHE_KEY)
    if payload is not None:
        return payload

    from .models import Sponsor
    from .serializers import SponsorSerializer

    sponsors = Sponsor.objects.filter(is_active=True).order_by("display_order")
    payload = SponsorSerializer(sponsors, many=True).data
    cache.set(SPONSOR_CACHE_KEY, payload, CACHE_TTL_SECONDS)
    return payload


def invalidate_sponsor_cache():
    cache.delete(SPONSOR_CACHE_KEY)
