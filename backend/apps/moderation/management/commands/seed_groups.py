from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Seeds the 4 RBAC groups from spec §15.6: SuperAdmin / Moderator /
    Support / Finance. SuperAdmin is represented by Django's built-in
    is_superuser flag (which already bypasses all permission checks) — the
    group exists mainly for labeling/organization. Moderator/Support/
    Finance get real per-model Django permissions, which is what actually
    scopes what they see in the admin (Django's has_module_permission
    already hides an app if the user has zero permissions on any of its
    models — no custom code needed for that part).
    """

    help = "Idempotently create/update the Syvantra RBAC groups and their permissions."

    def handle(self, *args, **options):
        moderator_perms = self._perms([
            ("accounts", "user", ["view_user", "change_user"]),
            ("trust", "report", ["view_report", "change_report"]),
            ("trust", "afkrecord", ["view_afkrecord"]),
            ("trust", "trustscorelog", ["view_trustscorelog"]),
            ("moderation", "banlog", ["view_banlog", "add_banlog"]),
            ("moderation", "matchanomalyflag", ["view_matchanomalyflag"]),
            ("clans", "clan", ["view_clan", "change_clan"]),
            ("tournaments", "tournament", ["view_tournament", "change_tournament"]),
            ("accounts", "bannednickname", ["view_bannednickname", "add_bannednickname", "delete_bannednickname"]),
        ])
        support_perms = self._perms([
            ("accounts", "user", ["view_user"]),
            ("matches", "match", ["view_match"]),
        ])
        finance_perms = self._perms([
            ("payments", "transaction", ["view_transaction", "change_transaction"]),
        ])

        self._seed_group("SuperAdmin", [])  # is_superuser covers everything; label only
        self._seed_group("Moderator", moderator_perms)
        self._seed_group("Support", support_perms)
        self._seed_group("Finance", finance_perms)

        self.stdout.write(self.style.SUCCESS("RBAC groups seeded: SuperAdmin, Moderator, Support, Finance"))

    def _perms(self, specs):
        perms = []
        for app_label, model, codenames in specs:
            for codename in codenames:
                try:
                    perms.append(Permission.objects.get(
                        content_type__app_label=app_label, content_type__model=model, codename=codename
                    ))
                except Permission.DoesNotExist:
                    self.stdout.write(self.style.WARNING(
                        f"Permission {app_label}.{codename} not found (yet) — run after migrate."
                    ))
        return perms

    def _seed_group(self, name, perms):
        group, _ = Group.objects.get_or_create(name=name)
        if perms:
            group.permissions.set(perms)
        return group
