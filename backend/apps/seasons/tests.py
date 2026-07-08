from datetime import date

from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User

from .models import Season, SeasonTier, UserSeasonProgress
from .services import award_match_xp, get_active_season, grant_premium_pass


def _make_season(is_active=True):
    season = Season.objects.create(
        name="Season 1", start_date=date.today(), end_date=date.today(), is_active=is_active
    )
    SeasonTier.objects.create(season=season, tier_number=1, xp_required=0)
    SeasonTier.objects.create(season=season, tier_number=2, xp_required=100)
    SeasonTier.objects.create(season=season, tier_number=3, xp_required=300)
    return season


class SeasonServiceTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="s1@test.com", nickname="Seasoned", password="StrongPass123")

    def test_get_active_season_returns_none_without_one(self):
        self.assertIsNone(get_active_season())

    def test_award_match_xp_accumulates(self):
        season = _make_season()
        award_match_xp(self.user, season, won=True)
        award_match_xp(self.user, season, won=False)
        progress = UserSeasonProgress.objects.get(season=season, user=self.user)
        self.assertEqual(progress.xp, 50 + 30 + 50)  # win + loss

    def test_current_tier_computed_from_xp(self):
        season = _make_season()
        progress = UserSeasonProgress.objects.create(season=season, user=self.user, xp=0)
        self.assertEqual(progress.current_tier, 1)
        progress.xp = 150
        progress.save(update_fields=["xp"])
        self.assertEqual(progress.current_tier, 2)
        progress.xp = 300
        progress.save(update_fields=["xp"])
        self.assertEqual(progress.current_tier, 3)

    def test_grant_premium_pass_noop_without_active_season(self):
        self.assertIsNone(grant_premium_pass(self.user))

    def test_grant_premium_pass_sets_flag(self):
        _make_season()
        progress = grant_premium_pass(self.user)
        self.assertTrue(progress.has_premium_pass)


class SeasonApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="s2@test.com", nickname="Seasoned2", password="StrongPass123")
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_active_season_404_when_none(self):
        response = self.client.get(reverse("season-active"))
        self.assertEqual(response.status_code, 404)

    def test_active_season_returns_tiers(self):
        _make_season()
        response = self.client.get(reverse("season-active"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["tiers"]), 3)

    def test_my_progress_creates_entry_on_first_call(self):
        _make_season()
        response = self.client.get(reverse("season-my-progress"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["xp"], 0)
        self.assertEqual(UserSeasonProgress.objects.filter(user=self.user).count(), 1)
