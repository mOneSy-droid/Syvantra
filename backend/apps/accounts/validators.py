import re

from django.core.cache import cache
from django.core.exceptions import ValidationError

NICKNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")

BANNED_NICKNAMES_CACHE_KEY = "accounts:banned_nicknames:v1"
BANNED_NICKNAMES_CACHE_TTL_SECONDS = 300

# Seed words used only by the initial data migration — the live, editable
# list lives in the BannedNickname model (admin-managed, see spec §15.4).
SEED_BANNED_NICKNAMES = [
    "admin", "administrator", "moderator", "syvantra", "root", "system",
    "support", "nigger", "chink", "faggot", "retard",
]


def get_banned_nicknames() -> set[str]:
    words = cache.get(BANNED_NICKNAMES_CACHE_KEY)
    if words is None:
        from .models import BannedNickname

        words = set(BannedNickname.objects.values_list("word", flat=True))
        cache.set(BANNED_NICKNAMES_CACHE_KEY, words, BANNED_NICKNAMES_CACHE_TTL_SECONDS)
    return words


def invalidate_banned_nicknames_cache():
    cache.delete(BANNED_NICKNAMES_CACHE_KEY)


def validate_nickname(value: str) -> None:
    if not NICKNAME_RE.match(value):
        raise ValidationError(
            "Nickname 3-20 belgidan iborat bo'lishi va faqat lotin harflari, "
            "raqam va pastki chiziqdan tashkil topishi kerak."
        )
    if value.lower() in get_banned_nicknames():
        raise ValidationError("Bu nickname taqiqlangan so'zlar ro'yxatida.")
