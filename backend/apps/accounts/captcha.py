"""
Captcha verification hook (spec §8: "Ro'yxatdan o'tish va login'da bot
hujumlariga qarshi"). Structurally wired into register/login now; becomes
live the moment CAPTCHA_ENABLED + CAPTCHA_SECRET_KEY are set to a real
hCaptcha/Turnstile site secret — no code changes needed at that point.
"""
import requests
from django.conf import settings

HCAPTCHA_VERIFY_URL = "https://hcaptcha.com/siteverify"


class CaptchaNotConfigured(Exception):
    pass


def verify_captcha(token: str | None) -> bool:
    if not settings.CAPTCHA_ENABLED:
        return True

    if not settings.CAPTCHA_SECRET_KEY:
        raise CaptchaNotConfigured(
            "CAPTCHA_ENABLED=True lekin CAPTCHA_SECRET_KEY sozlanmagan."
        )

    if not token:
        return False

    try:
        response = requests.post(
            HCAPTCHA_VERIFY_URL,
            data={"secret": settings.CAPTCHA_SECRET_KEY, "response": token},
            timeout=3,
        )
        response.raise_for_status()
    except requests.RequestException:
        # Fail closed: a captcha provider outage should not silently let
        # bot traffic through.
        return False

    return bool(response.json().get("success", False))
