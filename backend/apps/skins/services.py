from .models import UserSkinSelection


def get_loadout_for_steam_id(steam_id: str) -> dict:
    """The one function the CounterStrikeSharp-facing endpoint calls (see
    apps.skins.views.LoadoutView). Returns a JSON-safe dict — never raises
    for "no such player"/"not premium", since the plugin calls this on
    every connecting player and a miss is the normal case, not an error.

    `selections` is a LIST, not a dict keyed by weapon_classname: the
    camelCase renderer (djangorestframework-camel-case) recursively
    camelizes every dict *key* in the response tree, and it can't tell a
    structural field name apart from a data value used as a key — a dict
    keyed by "weapon_ak47" would get silently mangled into "weaponAk47".
    A list of {weapon_classname, ...} objects sidesteps that entirely.
    """
    from apps.accounts.models import User

    user = User.objects.filter(steam_id=steam_id).first()
    if user is None or not user.is_premium:
        return {"is_premium": False, "selections": []}

    selections = UserSkinSelection.objects.filter(user=user).select_related("skin")
    return {
        "is_premium": True,
        "selections": [
            {
                "weapon_classname": s.weapon_classname,
                "paint_kit_id": s.skin.paint_kit_id,
                "skin_name": s.skin.name,
            }
            for s in selections
        ],
    }
