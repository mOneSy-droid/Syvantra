from django.test import TestCase

from apps.accounts.models import User
from apps.matches.models import Match

from .models import MapBanAction, MapPool, MapVeto
from .services import VetoError, apply_ban, start_veto


class MapVetoServiceTests(TestCase):
    def setUp(self):
        self.captain_a = User.objects.create_user(
            email="captaina@test.com", nickname="CaptainA", password="StrongPass123"
        )
        self.captain_b = User.objects.create_user(
            email="captainb@test.com", nickname="CaptainB", password="StrongPass123"
        )
        self.match = Match.objects.create(game_mode="5v5 Competitive", map_name="", status=Match.Status.PENDING)
        # Start from a clean pool — the 0002 data migration seeds the real
        # Active Duty maps into this same table, which would otherwise sit
        # alongside these test-only entries and make "1 map remains" never
        # actually true.
        MapPool.objects.all().delete()
        self.maps = [
            MapPool.objects.create(name=f"Map{i}", display_order=i) for i in range(7)
        ]

    def test_start_veto_requires_at_least_two_active_maps(self):
        MapPool.objects.all().delete()
        MapPool.objects.create(name="OnlyOne")
        with self.assertRaises(VetoError):
            start_veto(self.match, self.captain_a, self.captain_b)

    def test_alternates_turns_between_captains(self):
        veto = start_veto(self.match, self.captain_a, self.captain_b)
        self.assertEqual(veto.turn, MapVeto.Turn.A)

        veto = apply_ban(veto, self.captain_a, self.maps[0].id)
        self.assertEqual(veto.turn, MapVeto.Turn.B)

        veto = apply_ban(veto, self.captain_b, self.maps[1].id)
        self.assertEqual(veto.turn, MapVeto.Turn.A)

    def test_wrong_captain_turn_raises(self):
        veto = start_veto(self.match, self.captain_a, self.captain_b)
        with self.assertRaises(VetoError):
            apply_ban(veto, self.captain_b, self.maps[0].id)

    def test_banning_already_banned_map_raises(self):
        veto = start_veto(self.match, self.captain_a, self.captain_b)
        veto = apply_ban(veto, self.captain_a, self.maps[0].id)
        with self.assertRaises(VetoError):
            apply_ban(veto, self.captain_b, self.maps[0].id)

    def test_full_veto_sequence_picks_last_remaining_map_and_updates_match(self):
        veto = start_veto(self.match, self.captain_a, self.captain_b)
        captains = [self.captain_a, self.captain_b]
        for i in range(6):  # 7 maps -> 6 bans -> 1 remains
            veto = apply_ban(veto, captains[i % 2], self.maps[i].id)

        veto.refresh_from_db()
        self.assertEqual(veto.status, MapVeto.Status.COMPLETED)
        self.assertEqual(veto.picked_map_id, self.maps[6].id)
        self.assertEqual(MapBanAction.objects.filter(veto=veto).count(), 6)

        self.match.refresh_from_db()
        self.assertEqual(self.match.map_name, self.maps[6].name)
        self.assertEqual(self.match.status, Match.Status.IN_PROGRESS)

    def test_cannot_ban_after_veto_completed(self):
        veto = start_veto(self.match, self.captain_a, self.captain_b)
        captains = [self.captain_a, self.captain_b]
        for i in range(6):
            veto = apply_ban(veto, captains[i % 2], self.maps[i].id)
        with self.assertRaises(VetoError):
            apply_ban(veto, self.captain_a, self.maps[6].id)

    def test_inactive_maps_excluded_from_pool(self):
        self.maps[0].is_active = False
        self.maps[0].save(update_fields=["is_active"])
        veto = start_veto(self.match, self.captain_a, self.captain_b)
        available_ids = set(veto.available_maps.values_list("id", flat=True))
        self.assertNotIn(self.maps[0].id, available_ids)
