from unittest.mock import patch

from django.test import TestCase

from apps.accounts.models import User
from apps.matches.models import Match
from apps.moderation.models import BanLog

from apps.social.services import create_party, invite_to_party, respond_to_friend_request, send_friend_request

from .queue_store import QueueStore
from .services import form_match, form_solo_test_match, get_active_party_id, run_anticheat_gate


def _make_users(n, elo_start=1000, elo_step=50):
    users = []
    for i in range(n):
        user = User.objects.create_user(
            email=f"player{i}@test.com", nickname=f"Player{i}", password="StrongPass123",
            elo_rating=elo_start + i * elo_step,
        )
        users.append(user)
    return users


class RunAnticheatGateTests(TestCase):
    def setUp(self):
        self.users = _make_users(3)

    @patch("apps.matchmaking.services.anticheat.run_pre_match_check", return_value=None)
    def test_all_clear_when_check_skipped(self, _mock):
        cleared, blocked = run_anticheat_gate([str(u.id) for u in self.users])
        self.assertEqual(set(cleared), {str(u.id) for u in self.users})
        self.assertEqual(blocked, [])

    @patch("apps.matchmaking.services.anticheat.run_pre_match_check")
    def test_high_score_user_is_blocked_and_suspended(self, mock_check):
        flagged = self.users[0]
        mock_check.side_effect = lambda user: 95.0 if user.id == flagged.id else 10.0

        cleared, blocked = run_anticheat_gate([str(u.id) for u in self.users])

        self.assertEqual(blocked, [str(flagged.id)])
        self.assertEqual(set(cleared), {str(u.id) for u in self.users[1:]})
        flagged.refresh_from_db()
        self.assertFalse(flagged.is_active)
        self.assertTrue(BanLog.objects.filter(user=flagged).exists())


class FormMatchTests(TestCase):
    def setUp(self):
        self.users = _make_users(10)

    def test_splits_roster_into_two_equal_teams(self):
        formed = form_match([str(u.id) for u in self.users], "5v5 Competitive")
        self.assertEqual(len(formed.team_a_ids), 5)
        self.assertEqual(len(formed.team_b_ids), 5)
        self.assertEqual(set(formed.team_a_ids) | set(formed.team_b_ids), {str(u.id) for u in self.users})

    def test_creates_match_and_participants(self):
        formed = form_match([str(u.id) for u in self.users], "5v5 Competitive")
        self.assertEqual(formed.match.status, Match.Status.PENDING)
        self.assertEqual(formed.match.participants.count(), 10)

    def test_picks_highest_elo_captain_per_team(self):
        formed = form_match([str(u.id) for u in self.users], "5v5 Competitive")
        team_a_users = [u for u in self.users if str(u.id) in formed.team_a_ids]
        team_b_users = [u for u in self.users if str(u.id) in formed.team_b_ids]
        self.assertEqual(formed.captain_a.id, max(team_a_users, key=lambda u: u.elo_rating).id)
        self.assertEqual(formed.captain_b.id, max(team_b_users, key=lambda u: u.elo_rating).id)


class FormSoloTestMatchTests(TestCase):
    def test_creates_in_progress_match_with_a_map_assigned(self):
        users = _make_users(1)
        match = form_solo_test_match([str(users[0].id)])
        self.assertEqual(match.status, Match.Status.IN_PROGRESS)
        self.assertTrue(match.map_name)
        self.assertEqual(match.participants.count(), 1)


class QueueStoreChannelTests(TestCase):
    def test_channel_registry_round_trips(self):
        store = QueueStore()
        store.set_channel("q", "user-1", "channel-abc")
        self.assertEqual(store.get_channel("q", "user-1"), "channel-abc")
        store.remove_channel("q", "user-1")
        self.assertIsNone(store.get_channel("q", "user-1"))

    def test_get_channel_missing_member_returns_none(self):
        store = QueueStore()
        self.assertIsNone(store.get_channel("q", "nobody"))

    def test_party_registry_round_trips(self):
        store = QueueStore()
        store.set_party("q", "user-1", "42")
        self.assertEqual(store.get_party("q", "user-1"), "42")
        store.remove_party("q", "user-1")
        self.assertIsNone(store.get_party("q", "user-1"))


class GetActivePartyIdTests(TestCase):
    def test_returns_none_without_a_party(self):
        user = _make_users(1)[0]
        self.assertIsNone(get_active_party_id(user))

    def test_returns_party_id_when_in_a_party(self):
        leader, friend = _make_users(2)
        req = send_friend_request(leader, friend)
        respond_to_friend_request(req, friend, accept=True)
        party = create_party(leader)
        invite_to_party(party, leader, friend)
        self.assertEqual(get_active_party_id(leader), str(party.id))
        self.assertEqual(get_active_party_id(friend), str(party.id))


class PartyAwareFormMatchTests(TestCase):
    def test_party_members_always_land_on_same_team(self):
        users = _make_users(10)
        leader, friend = users[0], users[1]
        req = send_friend_request(leader, friend)
        respond_to_friend_request(req, friend, accept=True)
        party = create_party(leader)
        invite_to_party(party, leader, friend)

        party_groups = {str(leader.id): str(party.id), str(friend.id): str(party.id)}

        # Run several times — team assignment is otherwise randomized, so
        # a single pass could pass by chance if the grouping were broken.
        for _ in range(15):
            formed = form_match([str(u.id) for u in users], "5v5 Competitive", party_groups)
            same_team = (
                str(leader.id) in formed.team_a_ids and str(friend.id) in formed.team_a_ids
            ) or (
                str(leader.id) in formed.team_b_ids and str(friend.id) in formed.team_b_ids
            )
            self.assertTrue(same_team, "party members ended up on opposite teams")
