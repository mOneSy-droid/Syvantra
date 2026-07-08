from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.cms.models import Sponsor

from .models import Tournament, TournamentRegistration
from .serializers import TournamentSerializer
from .services import generate_single_elimination_bracket, record_bracket_result


class BracketGeneratorTests(TestCase):
    def setUp(self):
        self.tournament = Tournament.objects.create(
            title="Test Cup", start_date=timezone.now(), end_date=timezone.now(), max_teams=8
        )

    def _register_n_solo_players(self, n):
        for i in range(n):
            user = User.objects.create_user(email=f"p{i}@test.com", nickname=f"Player{i}", password="StrongPass123")
            TournamentRegistration.objects.create(tournament=self.tournament, solo_user=user)

    def test_power_of_two_field_has_no_byes(self):
        self._register_n_solo_players(8)
        bracket = generate_single_elimination_bracket(self.tournament)
        round1 = [bm for bm in bracket if bm.round_number == 1]
        self.assertEqual(len(round1), 4)
        self.assertTrue(all(bm.team_a_id and bm.team_b_id for bm in round1))

    def test_non_power_of_two_field_gets_byes(self):
        self._register_n_solo_players(5)
        bracket = generate_single_elimination_bracket(self.tournament)
        round1 = [bm for bm in bracket if bm.round_number == 1]
        # bracket_size=8, so round1 has 4 matches, 3 of them byes (5 real + 3 nulls)
        self.assertEqual(len(round1), 4)
        byes = [bm for bm in round1 if bm.winner_id is not None]
        self.assertEqual(len(byes), 3)

    def test_bracket_has_correct_round_count(self):
        self._register_n_solo_players(8)
        bracket = generate_single_elimination_bracket(self.tournament)
        rounds = {bm.round_number for bm in bracket}
        self.assertEqual(rounds, {1, 2, 3})
        final = [bm for bm in bracket if bm.round_number == 3]
        self.assertEqual(len(final), 1)

    def test_recording_result_advances_winner(self):
        self._register_n_solo_players(4)
        bracket = generate_single_elimination_bracket(self.tournament)
        round1 = sorted([bm for bm in bracket if bm.round_number == 1], key=lambda b: b.slot_number)
        record_bracket_result(round1[0], round1[0].team_a)

        final = [bm for bm in bracket if bm.round_number == 2][0]
        final.refresh_from_db()
        self.assertEqual(final.team_a_id, round1[0].team_a_id)

    def test_rejects_bracket_with_fewer_than_two_registrations(self):
        self._register_n_solo_players(1)
        with self.assertRaises(ValueError):
            generate_single_elimination_bracket(self.tournament)


class TournamentSponsorTests(TestCase):
    def test_serializer_includes_attached_sponsors(self):
        tournament = Tournament.objects.create(
            title="Sponsored Cup", start_date=timezone.now(), end_date=timezone.now(),
        )
        logo = SimpleUploadedFile("logo.jpg", b"fake-logo-bytes", content_type="image/jpeg")
        sponsor = Sponsor.objects.create(name="ACME", logo=logo)
        tournament.sponsors.add(sponsor)

        data = TournamentSerializer(tournament).data
        self.assertEqual(len(data["sponsors"]), 1)
        self.assertEqual(data["sponsors"][0]["name"], "ACME")
