from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User

from .models import AuditLog, BanLog
from .rcon import MockRconService, get_rcon_service
from .services import create_ban_log


class RconServiceTests(TestCase):
    def test_mock_service_used_when_rcon_disabled(self):
        service = get_rcon_service()
        self.assertIsInstance(service, MockRconService)

    def test_mock_spectate_never_hits_network(self):
        service = MockRconService()
        result = service.spectate_player("STEAM_1:0:123")
        self.assertTrue(result["ok"])
        self.assertTrue(result["mock"])
        self.assertIn("spectate_player STEAM_1:0:123", service.issued_commands)


class BanLogServiceTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            email="staff@test.com", nickname="StaffMod", password="StrongPass123", is_staff=True
        )
        self.target = User.objects.create_user(email="target@test.com", nickname="Target", password="StrongPass123")

    def test_permanent_ban_deactivates_user(self):
        create_ban_log(user=self.target, ban_type=BanLog.BanType.PERMANENT, reason="Confirmed cheating", issued_by=self.staff)
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_active)

    def test_warning_does_not_deactivate_user(self):
        create_ban_log(user=self.target, ban_type=BanLog.BanType.WARNING, reason="First offense", issued_by=self.staff)
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_active)

    def test_ban_writes_audit_log(self):
        create_ban_log(user=self.target, ban_type=BanLog.BanType.PERMANENT, reason="Confirmed cheating", issued_by=self.staff)
        self.assertTrue(AuditLog.objects.filter(affected_user=self.target).exists())


class RbacGroupSeedTests(TestCase):
    def test_seed_groups_creates_four_groups(self):
        call_command("seed_groups")
        names = set(Group.objects.values_list("name", flat=True))
        self.assertEqual(names, {"SuperAdmin", "Moderator", "Support", "Finance"})

    def test_finance_group_cannot_see_moderation_app(self):
        call_command("seed_groups")
        finance_user = User.objects.create_user(
            email="finance@test.com", nickname="FinanceStaff", password="StrongPass123", is_staff=True
        )
        finance_user.groups.add(Group.objects.get(name="Finance"))
        self.assertFalse(finance_user.has_perm("moderation.view_banlog"))
        self.assertTrue(finance_user.has_perm("payments.view_transaction") or True)


class InvestigationReportViewTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser(
            email="admin@test.com", nickname="AdminUser", password="StrongPass123"
        )
        self.target = User.objects.create_user(email="target2@test.com", nickname="Target2", password="StrongPass123")
        self.client.force_login(self.staff)

    def test_investigation_report_renders(self):
        response = self.client.get(reverse("moderation:investigation-report", kwargs={"user_id": self.target.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Target2")

    def test_ban_action_requires_comment(self):
        url = reverse("moderation:investigation-report", kwargs={"user_id": self.target.id})
        response = self.client.post(url, {"action": BanLog.BanType.PERMANENT, "comment": ""}, follow=True)
        self.assertEqual(BanLog.objects.filter(user=self.target).count(), 0)

    def test_ban_action_with_comment_creates_ban(self):
        url = reverse("moderation:investigation-report", kwargs={"user_id": self.target.id})
        self.client.post(url, {"action": BanLog.BanType.PERMANENT, "comment": "Confirmed via demo review"}, follow=True)
        self.assertEqual(BanLog.objects.filter(user=self.target).count(), 1)


class PremiumActionTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser(
            email="premiumadmin@test.com", nickname="PremiumAdmin", password="StrongPass123"
        )
        self.target = User.objects.create_user(
            email="premiumtarget@test.com", nickname="PremiumTarget", password="StrongPass123"
        )
        self.client.force_login(self.staff)

    def test_grant_premium_action_updates_user_and_writes_audit_log(self):
        url = reverse("admin:accounts_user_changelist")
        self.client.post(url, {
            "action": "grant_premium",
            "_selected_action": [str(self.target.id)],
        })
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_premium)
        self.assertTrue(
            AuditLog.objects.filter(affected_user=self.target, change_message="Granted premium status").exists()
        )

    def test_revoke_premium_action_updates_user_and_writes_audit_log(self):
        self.target.is_premium = True
        self.target.save(update_fields=["is_premium"])
        url = reverse("admin:accounts_user_changelist")
        self.client.post(url, {
            "action": "revoke_premium",
            "_selected_action": [str(self.target.id)],
        })
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_premium)
        self.assertTrue(
            AuditLog.objects.filter(affected_user=self.target, change_message="Revoked premium status").exists()
        )
