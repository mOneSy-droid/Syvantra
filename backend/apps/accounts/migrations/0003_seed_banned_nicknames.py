from django.db import migrations

from apps.accounts.validators import SEED_BANNED_NICKNAMES


def seed_banned_nicknames(apps, schema_editor):
    BannedNickname = apps.get_model("accounts", "BannedNickname")
    BannedNickname.objects.bulk_create(
        [BannedNickname(word=word) for word in SEED_BANNED_NICKNAMES],
        ignore_conflicts=True,
    )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_bannednickname"),
    ]

    operations = [
        migrations.RunPython(seed_banned_nicknames, noop_reverse),
    ]
