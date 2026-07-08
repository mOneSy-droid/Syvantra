from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.realtime.models import WinProbabilitySnapshot

from .models import Highlight, Match, MatchParticipant
from .services import detect_highlights_for_match


class MatchApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u1@test.com", nickname="Winner1", password="StrongPass123")
        self.opponent = User.objects.create_user(email="u2@test.com", nickname="Loser1", password="StrongPass123")

        self.match = Match.objects.create(
            map_name="Mirage",
            status=Match.Status.COMPLETED,
            winner_team=Match.Team.A,
            team_a_score=13,
            team_b_score=8,
            started_at=timezone.now(),
            ended_at=timezone.now(),
        )
        MatchParticipant.objects.create(
            match=self.match, user=self.user, team=Match.Team.A,
            kills=20, deaths=10, assists=5, headshots=8, adr=90.0,
            elo_before=1000, elo_after=1025,
        )
        MatchParticipant.objects.create(
            match=self.match, user=self.opponent, team=Match.Team.B,
            kills=10, deaths=20, assists=2, headshots=2, adr=50.0,
            elo_before=1000, elo_after=980,
        )

    def _auth(self, user):
        from rest_framework_simplejwt.tokens import RefreshToken

        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_match_history_shape(self):
        self._auth(self.user)
        response = self.client.get(reverse("match-history"))
        self.assertEqual(response.status_code, 200)
        # response.data is DRF's pre-render dict (snake_case); the frontend
        # only ever sees the rendered camelCase JSON, so assert against that.
        body = response.json()
        self.assertIn("items", body)
        self.assertIn("totalPages", body)
        item = body["items"][0]
        for key in ["id", "gameMode", "mapName", "result", "score", "kills", "deaths", "assists", "kd", "date", "eloDiff"]:
            self.assertIn(key, item)
        self.assertEqual(item["result"], "win")
        self.assertEqual(item["eloDiff"], 25)

    def test_match_detail_shape(self):
        self._auth(self.user)
        response = self.client.get(reverse("match-detail", kwargs={"pk": self.match.id}))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        for key in ["id", "gameMode", "mapName", "result", "score", "date", "duration", "eloChange", "teamA", "teamB"]:
            self.assertIn(key, body)
        self.assertEqual(len(body["teamA"]), 1)
        self.assertEqual(body["teamA"][0]["nickname"], "Winner1")

    def test_leaderboard_shape_and_ranking(self):
        response = self.client.get(reverse("leaderboard"))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("items", body)
        self.assertIn("totalPages", body)
        ranks = [item["rank"] for item in body["items"]]
        self.assertEqual(ranks, sorted(ranks))


class HighlightDetectionTests(APITestCase):
    def setUp(self):
        self.mvp_user = User.objects.create_user(email="mvp@test.com", nickname="MvpPlayer", password="StrongPass123")
        self.teammate = User.objects.create_user(email="tm@test.com", nickname="Teammate", password="StrongPass123")
        self.opponent = User.objects.create_user(email="opp@test.com", nickname="Opponent", password="StrongPass123")

        self.match = Match.objects.create(
            map_name="Inferno", status=Match.Status.COMPLETED, winner_team=Match.Team.A,
            started_at=timezone.now(), ended_at=timezone.now(),
        )
        MatchParticipant.objects.create(
            match=self.match, user=self.mvp_user, team=Match.Team.A, kills=25, deaths=8, assists=6,
        )
        MatchParticipant.objects.create(
            match=self.match, user=self.teammate, team=Match.Team.A, kills=10, deaths=12, assists=3,
        )
        MatchParticipant.objects.create(
            match=self.match, user=self.opponent, team=Match.Team.B, kills=15, deaths=20, assists=4,
        )

    def test_mvp_highlight_created_for_best_composite_score(self):
        detect_highlights_for_match(self.match)
        mvp_highlights = Highlight.objects.filter(
            match=self.match, highlight_type=Highlight.HighlightType.MVP_PERFORMANCE
        )
        self.assertEqual(mvp_highlights.count(), 1)
        self.assertEqual(mvp_highlights.first().user_id, self.mvp_user.id)

    def test_no_biggest_comeback_without_snapshots(self):
        detect_highlights_for_match(self.match)
        self.assertFalse(
            Highlight.objects.filter(
                match=self.match, highlight_type=Highlight.HighlightType.BIGGEST_COMEBACK
            ).exists()
        )

    def test_biggest_comeback_detected_from_win_probability_history(self):
        WinProbabilitySnapshot.objects.create(match=self.match, round_number=10, team_a_probability=0.08)
        detect_highlights_for_match(self.match)
        comeback = Highlight.objects.filter(
            match=self.match, highlight_type=Highlight.HighlightType.BIGGEST_COMEBACK
        )
        self.assertEqual(comeback.count(), 1)
        self.match.refresh_from_db()
        self.assertTrue(self.match.biggest_comeback)

    def test_highlights_endpoint_returns_created_highlights(self):
        detect_highlights_for_match(self.match)
        response = self.client.get(reverse("match-highlights", kwargs={"pk": self.match.id}))
        self.assertEqual(response.status_code, 200)
        types = {item["highlightType"] for item in response.json()}
        self.assertIn("mvp_performance", types)

    def test_recent_highlights_endpoint_is_public(self):
        detect_highlights_for_match(self.match)
        response = self.client.get(reverse("highlights-recent"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("items", response.json())
