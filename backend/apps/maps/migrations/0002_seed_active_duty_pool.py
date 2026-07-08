from django.db import migrations

ACTIVE_DUTY_MAPS = [
    "Dust II", "Mirage", "Inferno", "Nuke", "Overpass", "Ancient", "Anubis",
]


def seed_active_duty_pool(apps, schema_editor):
    MapPool = apps.get_model("maps", "MapPool")
    MapPool.objects.bulk_create(
        [MapPool(name=name, display_order=i) for i, name in enumerate(ACTIVE_DUTY_MAPS)],
        ignore_conflicts=True,
    )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("maps", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_active_duty_pool, noop_reverse),
    ]
