from django import template

register = template.Library()

# Purely cosmetic (spec: "chiroyli uslubda qil" — make the stock admin app
# list less plain) — one emoji per app_label, shown on the card-grid
# override of admin/app_list.html. Falls back to a generic box for any app
# not listed here (new apps keep working with zero changes).
APP_ICONS = {
    "accounts": "\U0001F464",
    "auth": "\U0001F510",
    "otp_totp": "\U0001F511",
    "clans": "⚔️",
    "cms": "\U0001F5BC️",
    "maps": "\U0001F5FA️",
    "matches": "\U0001F3AE",
    "matchmaking": "\U0001F3AF",
    "moderation": "\U0001F6E1️",
    "payments": "\U0001F4B3",
    "realtime": "\U0001F4E1",
    "seasons": "\U0001F396️",
    "skins": "\U0001F3A8",
    "social": "\U0001F91D",
    "tournaments": "\U0001F3C6",
    "trust": "\U0001F6A9",
}


@register.filter
def app_icon(app_label):
    return APP_ICONS.get(app_label, "\U0001F4E6")
