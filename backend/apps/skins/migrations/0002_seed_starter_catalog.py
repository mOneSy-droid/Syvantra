from django.db import migrations

# Illustrative starter catalog — paint_kit_id values are commonly-cited
# well-known IDs (Redline/Asiimov/Dragon Lore/Fade etc.) but not guaranteed
# accurate for every CS2 client build. Verify against your server's
# items_game.txt before relying on them; the admin panel can edit these
# freely afterward (see apps.skins.models.WeaponSkin docstring).
STARTER_CATALOG = [
    ("weapon_ak47", "AK-47 | Redline", 282, 0),
    ("weapon_ak47", "AK-47 | Fire Serpent", 181, 1),
    ("weapon_awp", "AWP | Asiimov", 279, 0),
    ("weapon_awp", "AWP | Dragon Lore", 344, 1),
    ("weapon_m4a1_silencer", "M4A1-S | Hyper Beast", 427, 0),
    ("weapon_deagle", "Desert Eagle | Blaze", 38, 0),
    ("weapon_glock", "Glock-18 | Fade", 38, 0),
]


def seed_starter_catalog(apps, schema_editor):
    WeaponSkin = apps.get_model("skins", "WeaponSkin")
    WeaponSkin.objects.bulk_create(
        [
            WeaponSkin(weapon_classname=weapon, name=name, paint_kit_id=paint_kit_id, display_order=order)
            for weapon, name, paint_kit_id, order in STARTER_CATALOG
        ]
    )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("skins", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_starter_catalog, noop_reverse),
    ]
