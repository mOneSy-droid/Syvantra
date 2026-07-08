from unittest.mock import patch

import requests
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.matches.models import Match, MatchParticipant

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


class OverlayApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="p1@test.com", nickname="StreamPlayer", password="StrongPass123")
        self.match = Match.objects.create(
            map_name="Nuke", status=Match.Status.IN_PROGRESS, team_a_score=7, team_b_score=5,
        )
        MatchParticipant.objects.create(match=self.match, user=self.user, team=Match.Team.A, kills=12, deaths=6)
        WinProbabilitySnapshot.objects.create(match=self.match, round_number=12, team_a_probability=0.63)

    def test_overlay_json_is_public_and_shaped_correctly(self):
        # No auth credentials set — confirms AllowAny (OBS can't send a JWT header).
        response = self.client.get(reverse("overlay-match-data", kwargs={"pk": self.match.id}))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["mapName"], "Nuke")
        self.assertEqual(body["teamAScore"], 7)
        self.assertEqual(body["winProbability"]["teamAProbability"], 0.63)
        self.assertEqual(len(body["participants"]), 1)
        self.assertEqual(body["participants"][0]["nickname"], "StreamPlayer")

    def test_overlay_json_handles_no_snapshot_yet(self):
        match = Match.objects.create(map_name="Anubis", status=Match.Status.PENDING)
        response = self.client.get(reverse("overlay-match-data", kwargs={"pk": match.id}))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["winProbability"])

    def test_overlay_embed_page_renders(self):
        response = self.client.get(reverse("overlay-match-embed", kwargs={"pk": self.match.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, str(self.match.id))

    def test_overlay_404s_for_missing_match(self):
        response = self.client.get(reverse("overlay-match-data", kwargs={"pk": 999999}))
        self.assertEqual(response.status_code, 404)
