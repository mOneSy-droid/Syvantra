from django.test import TestCase

from apps.accounts.models import User
from apps.moderation.models import BanLog

from .models import AFKRecord, Report
from .services import record_afk


class TrustScoreEscalationTests(TestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(email="r@test.com", nickname="Reporter", password="StrongPass123")
        self.target = User.objects.create_user(email="t@test.com", nickname="Target", password="StrongPass123")

    def test_report_applies_weight(self):
        self.assertEqual(self.target.trust_score, 100)
        Report.objects.create(reporter=self.reporter, reported_user=self.target, category=Report.Category.CHEATING)
        self.target.refresh_from_db()
        self.assertEqual(self.target.trust_score, 85)

    def test_three_reports_in_24h_escalate_to_review_queue(self):
        for _ in range(3):
            Report.objects.create(
                reporter=self.reporter, reported_user=self.target, category=Report.Category.TOXIC_CHAT
            )
        self.target.refresh_from_db()
        self.assertTrue(self.target.review_queue)

    def test_two_reports_do_not_escalate(self):
        for _ in range(2):
            Report.objects.create(
                reporter=self.reporter, reported_user=self.target, category=Report.Category.TOXIC_CHAT
            )
        self.target.refresh_from_db()
        self.assertFalse(self.target.review_queue)

    def test_trust_score_never_goes_below_zero(self):
        for _ in range(20):
            Report.objects.create(
                reporter=self.reporter, reported_user=self.target, category=Report.Category.CHEATING
            )
        self.target.refresh_from_db()
        self.assertEqual(self.target.trust_score, 0)
        self.assertEqual(self.target.queue_tier, "banned")


class AfkLadderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="afk@test.com", nickname="AfkUser", password="StrongPass123")

    def test_first_offense_is_warning_only(self):
        record_afk(self.user, match=None, minutes_afk=5)
        self.assertEqual(BanLog.objects.filter(user=self.user).count(), 0)

    def test_third_offense_produces_temporary_ban(self):
        for _ in range(3):
            record_afk(self.user, match=None, minutes_afk=5)
        self.assertEqual(AFKRecord.objects.filter(user=self.user).count(), 3)
        self.assertTrue(BanLog.objects.filter(user=self.user, ban_type=BanLog.BanType.TEMPORARY).exists())
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
