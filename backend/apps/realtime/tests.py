from unittest.mock import patch

import requests
from django.test import TestCase

from apps.matches.models import Match

from .models import WinProbabilitySnapshot
from .services import detect_biggest_comeback, fetch_win_probability


class WinProbabilityTests(TestCase):
    def test_fetch_defaults_to_half_on_service_failure(self):
        with patch(
            "apps.realtime.services.requests.post",
            side_effect=requests.exceptions.ConnectionError("ml_service unreachable"),
        ):
            prob = fetch_win_probability({"elo_diff": 0})
        self.assertEqual(prob, 0.5)

    def test_biggest_comeback_detected(self):
        match = Match.objects.create(map_name="Inferno", status=Match.Status.COMPLETED, winner_team=Match.Team.A)
        WinProbabilitySnapshot.objects.create(match=match, round_number=1, team_a_probability=0.55)
        WinProbabilitySnapshot.objects.create(match=match, round_number=10, team_a_probability=0.12)
        WinProbabilitySnapshot.objects.create(match=match, round_number=20, team_a_probability=0.90)

        result = detect_biggest_comeback(match)

        self.assertTrue(result)
        match.refresh_from_db()
        self.assertTrue(match.biggest_comeback)
        self.assertAlmostEqual(match.lowest_winner_win_probability, 0.12)

    def test_no_comeback_when_winner_always_favored(self):
        match = Match.objects.create(map_name="Inferno", status=Match.Status.COMPLETED, winner_team=Match.Team.A)
        WinProbabilitySnapshot.objects.create(match=match, round_number=1, team_a_probability=0.80)
        WinProbabilitySnapshot.objects.create(match=match, round_number=20, team_a_probability=0.95)

        result = detect_biggest_comeback(match)

        self.assertFalse(result)
