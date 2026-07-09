from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class WeaponSkin(TimeStampedModel):
    """Admin-curated skin catalog for the Premium skin changer. Applied
    server-side by a CounterStrikeSharp plugin on the operator's own CS2
    server (see server-plugins/SyvantraSkinChanger/) — this never touches
    a player's local game files, so it carries none of the VAC risk a
    client-side skin changer would.

    `paint_kit_id` values are best-effort/illustrative for the seeded
    starter catalog — verify them against your server's actual
    items_game.txt before relying on them; getting one wrong just means
    the wrong (but still valid) skin renders, not a security issue.
    """

    weapon_classname = models.CharField(
        max_length=64, help_text="CS2 weapon entity classname, e.g. weapon_ak47."
    )
    name = models.CharField(max_length=128, help_text="Display name, e.g. \"AK-47 | Redline\".")
    paint_kit_id = models.PositiveIntegerField(help_text="Paint kit index from items_game.txt.")
    image_url = models.URLField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["weapon_classname", "display_order", "name"]

    def __str__(self):
        return f"{self.name} ({self.weapon_classname})"


class UserSkinSelection(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="skin_selections", on_delete=models.CASCADE
    )
    weapon_classname = models.CharField(max_length=64)
    skin = models.ForeignKey(WeaponSkin, related_name="selected_by", on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "weapon_classname"], name="one_skin_per_weapon_per_user"),
        ]

    def __str__(self):
        return f"{self.user.nickname}: {self.weapon_classname} -> {self.skin.name}"
