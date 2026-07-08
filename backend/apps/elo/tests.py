from datetime import date

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.matches.models import Highlight, Match, MatchParticipant
from apps.seasons.models import Season, UserSeasonProgress

from .calculator import compute_elo, elo_to_level, elo_to_rank, k_factor_for
from .tasks import apply_match_result


class ComputeEloTests(SimpleTestCase):
    def test_equal_elo_exchange_is_symmetric(self):
        result = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20)
        self.assertEqual(result.winner_delta, 10)
        self.assertEqual(result.loser_delta, -10)

    def test_underdog_winner_gains_more(self):
        favored = compute_elo(winner_elo=1800, loser_elo=1200, winner_k=20, loser_k=20)
        underdog = compute_elo(winner_elo=1200, loser_elo=1800, winner_k=20, loser_k=20)
        self.assertLess(favored.winner_delta, underdog.winner_delta)

    def test_win_streak_bonus_applied(self):
        base = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20)
        streaking = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20, winner_win_streak=3)
        self.assertEqual(streaking.winner_delta - base.winner_delta, 3)

    def test_win_streak_bonus_is_capped(self):
        capped = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20, winner_win_streak=100)
        five_streak = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20, winner_win_streak=5)
        self.assertEqual(capped.winner_delta, five_streak.winner_delta)

    def test_mvp_bonus_applied(self):
        base = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20)
        mvp = compute_elo(winner_elo=1500, loser_elo=1500, winner_k=20, loser_k=20, winner_is_mvp=True)
        self.assertEqual(mvp.winner_delta - base.winner_delta, 5)

    def test_low_elo_lose_protection_floor(self):
        result = compute_elo(winner_elo=2500, loser_elo=800, winner_k=40, loser_k=40)
        self.assertGreaterEqual(result.loser_delta, -5)

    def test_k_factor_thresholds(self):
        self.assertEqual(k_factor_for(0), 40)
        self.assertEqual(k_factor_for(29), 40)
        self.assertEqual(k_factor_for(30), 20)
        self.assertEqual(k_factor_for(1000), 20)


class RankTierTests(SimpleTestCase):
    def test_rookie_at_zero(self):
        self.assertTrue(elo_to_rank(0).startswith("Rookie"))

    def test_legend_has_no_subtier(self):
        self.assertEqual(elo_to_rank(3200), "Legend")

    def test_monotonic_progression(self):
        tiers_seen = [elo_to_rank(elo) for elo in range(0, 3500, 250)]
        # Sanity: distinct tiers appear as ELO climbs (not all identical).
        self.assertGreater(len(set(tiers_seen)), 3)

    def test_level_is_monotonic_and_never_zero(self):
        self.assertEqual(elo_to_level(0), 1)
        self.assertEqual(elo_to_level(500), 1)
        self.assertGreater(elo_to_level(2000), elo_to_level(500))

    def test_level_matches_faceit_style_thresholds(self):
        self.assertEqual(elo_to_level(0), 1)
        self.assertEqual(elo_to_level(799), 1)
        self.assertEqual(elo_to_level(800), 2)
        self.assertEqual(elo_to_level(1000), 3)
        self.assertEqual(elo_to_level(2600), 10)

    def test_level_is_capped_at_10(self):
        self.assertEqual(elo_to_level(5000), 10)
        self.assertEqual(elo_to_level(100000), 10)


class ApplyMatchResultTaskTests(TestCase):
    """Covers the full apply_match_result integration — not just ELO math,
    but that it also hooks highlight detection (apps.matches.services) and
    season XP awarding (apps.seasons.services), both wired in this round."""

    def setUp(self):
        self.winner = User.objects.create_user(
            email="w@test.com", nickname="Winner", password="StrongPass123", elo_rating=1000,
        )
        self.loser = User.objects.create_user(
            email="l@test.com", nickname="Loser", password="StrongPass123", elo_rating=1000,
        )
        self.match = Match.objects.create(
            map_name="Mirage", status=Match.Status.COMPLETED, winner_team=Match.Team.A,
            started_at=timezone.now(), ended_at=timezone.now(),
        )
        MatchParticipant.objects.create(match=self.match, user=self.winner, team=Match.Team.A, kills=20, deaths=5, assists=3)
        MatchParticipant.objects.create(match=self.match, user=self.loser, team=Match.Team.B, kills=5, deaths=20, assists=1)

    def test_applies_elo_and_marks_match(self):
        apply_match_result(self.match.id)
        self.match.refresh_from_db()
        self.winner.refresh_from_db()
        self.loser.refresh_from_db()
        self.assertTrue(self.match.elo_applied)
        self.assertGreater(self.winner.elo_rating, 1000)
        self.assertLess(self.loser.elo_rating, 1000)

    def test_creates_mvp_highlight(self):
        apply_match_result(self.match.id)
        self.assertTrue(
            Highlight.objects.filter(
                match=self.match, highlight_type=Highlight.HighlightType.MVP_PERFORMANCE, user=self.winner
            ).exists()
        )

    def test_awards_season_xp_when_season_active(self):
        Season.objects.create(name="S1", start_date=date.today(), end_date=date.today(), is_active=True)
        apply_match_result(self.match.id)
        winner_progress = UserSeasonProgress.objects.get(user=self.winner)
        loser_progress = UserSeasonProgress.objects.get(user=self.loser)
        self.assertEqual(winner_progress.xp, 50 + 30)
        self.assertEqual(loser_progress.xp, 50)

    def test_no_season_progress_created_without_active_season(self):
        apply_match_result(self.match.id)
        self.assertEqual(UserSeasonProgress.objects.count(), 0)

    def test_running_twice_is_a_noop(self):
        apply_match_result(self.match.id)
        self.winner.refresh_from_db()
        elo_after_first = self.winner.elo_rating
        result = apply_match_result(self.match.id)
        self.assertFalse(result["applied"])
        self.winner.refresh_from_db()
        self.assertEqual(self.winner.elo_rating, elo_after_first)
