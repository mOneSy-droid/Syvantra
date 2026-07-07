import re

from django.core.exceptions import ValidationError

NICKNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")

# Small seed list — extensible via admin-managed blacklist later (doc §15.4
# mentions moderators managing this list; this is the code-level baseline).
NICKNAME_BLACKLIST = {
    "admin", "administrator", "moderator", "syvantra", "root", "system",
    "support", "nigger", "chink", "faggot", "retard",
}


def validate_nickname(value: str) -> None:
    if not NICKNAME_RE.match(value):
        raise ValidationError(
            "Nickname 3-20 belgidan iborat bo'lishi va faqat lotin harflari, "
            "raqam va pastki chiziqdan tashkil topishi kerak."
        )
    if value.lower() in NICKNAME_BLACKLIST:
        raise ValidationError("Bu nickname taqiqlangan so'zlar ro'yxatida.")
