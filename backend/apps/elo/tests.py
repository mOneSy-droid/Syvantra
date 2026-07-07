from django.test import SimpleTestCase

from .calculator import compute_elo, elo_to_level, elo_to_rank, k_factor_for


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
        self.assertEqual(elo_to_level(500), 2)
        self.assertGreater(elo_to_level(2000), elo_to_level(500))
