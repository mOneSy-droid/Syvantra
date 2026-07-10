from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.matches.models import Match, MatchParticipant

from .models import Clan, ClanChallenge, ClanJoinRequest, ClanMembership


class ClanPremiumGateTests(APITestCase):
    def setUp(self):
        self.free_user = User.objects.create_user(
            email="free@test.com", nickname="FreeUser", password="StrongPass123"
        )
        self.premium_user = User.objects.create_user(
            email="premium@test.com", nickname="PremiumUser", password="StrongPass123", is_premium=True,
        )

    def _auth(self, user):
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_non_premium_user_cannot_create_clan(self):
        self._auth(self.free_user)
        response = self.client.post("/api/v1/clans/", {"name": "FreeClan", "tag": "FREE"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Clan.objects.filter(name="FreeClan").exists())

    def test_premium_gate_message_is_translated(self):
        self._auth(self.free_user)
        response = self.client.post(
            "/api/v1/clans/", {"name": "FreeClan2", "tag": "FRE2"},
            format="json", HTTP_ACCEPT_LANGUAGE="en",
        )
        self.assertEqual(response.json()["detail"], "A Premium subscription is required to create a clan.")

    def test_premium_user_can_create_clan(self):
        self._auth(self.premium_user)
        response = self.client.post("/api/v1/clans/", {"name": "PremiumClan", "tag": "PREM"}, format="json")
        self.assertEqual(response.status_code, 201)
        clan = Clan.objects.get(name="PremiumClan")
        self.assertEqual(clan.owner_id, self.premium_user.id)
        self.assertTrue(
            ClanMembership.objects.filter(
                clan=clan, user=self.premium_user, role=ClanMembership.Role.LEADER
            ).exists()
        )

    def test_non_premium_user_can_still_join_and_leave_a_clan(self):
        clan = Clan.objects.create(name="ExistingClan", tag="EXST", owner=self.premium_user)
        ClanMembership.objects.create(clan=clan, user=self.premium_user, role=ClanMembership.Role.LEADER)

        self._auth(self.free_user)
        join_response = self.client.post(f"/api/v1/clans/{clan.id}/join/")
        self.assertEqual(join_response.status_code, 201)
        join_request_id = join_response.json()["id"]
        self.assertFalse(ClanMembership.objects.filter(clan=clan, user=self.free_user).exists())

        # Leader accepts the pending request — only then does membership exist.
        self._auth(self.premium_user)
        accept_response = self.client.post(f"/api/v1/clan-join-requests/{join_request_id}/accept/")
        self.assertEqual(accept_response.status_code, 200)
        self.assertTrue(ClanMembership.objects.filter(clan=clan, user=self.free_user).exists())

        self._auth(self.free_user)
        leave_response = self.client.post(f"/api/v1/clans/{clan.id}/leave/")
        self.assertEqual(leave_response.status_code, 200)

    def test_clan_join_request_rejected_by_leader_does_not_create_membership(self):
        clan = Clan.objects.create(name="RejectClan", tag="REJ", owner=self.premium_user)
        ClanMembership.objects.create(clan=clan, user=self.premium_user, role=ClanMembership.Role.LEADER)

        self._auth(self.free_user)
        join_response = self.client.post(f"/api/v1/clans/{clan.id}/join/")
        join_request_id = join_response.json()["id"]

        self._auth(self.premium_user)
        reject_response = self.client.post(f"/api/v1/clan-join-requests/{join_request_id}/reject/")
        self.assertEqual(reject_response.status_code, 200)
        self.assertFalse(ClanMembership.objects.filter(clan=clan, user=self.free_user).exists())
        self.assertEqual(
            ClanJoinRequest.objects.get(pk=join_request_id).status, ClanJoinRequest.Status.REJECTED
        )

    def test_only_clan_leader_can_accept_join_requests(self):
        clan = Clan.objects.create(name="LeaderOnlyClan", tag="LDR", owner=self.premium_user)
        ClanMembership.objects.create(clan=clan, user=self.premium_user, role=ClanMembership.Role.LEADER)

        self._auth(self.free_user)
        join_response = self.client.post(f"/api/v1/clans/{clan.id}/join/")
        join_request_id = join_response.json()["id"]

        # The requester themselves cannot accept their own request.
        accept_response = self.client.post(f"/api/v1/clan-join-requests/{join_request_id}/accept/")
        self.assertEqual(accept_response.status_code, 403)


class ClanWarTests(APITestCase):
    def setUp(self):
        self.leader_a = User.objects.create_user(
            email="leadera@test.com", nickname="LeaderA", password="StrongPass123", is_premium=True,
        )
        self.leader_b = User.objects.create_user(
            email="leaderb@test.com", nickname="LeaderB", password="StrongPass123", is_premium=True,
        )
        self.clan_a = Clan.objects.create(name="ClanAlpha", tag="ALFA", owner=self.leader_a)
        self.clan_b = Clan.objects.create(name="ClanBravo", tag="BRVO", owner=self.leader_b)
        ClanMembership.objects.create(clan=self.clan_a, user=self.leader_a, role=ClanMembership.Role.LEADER)
        ClanMembership.objects.create(clan=self.clan_b, user=self.leader_b, role=ClanMembership.Role.LEADER)

        for clan, tag in ((self.clan_a, "A"), (self.clan_b, "B")):
            for i in range(4):
                member = User.objects.create_user(
                    email=f"member{tag}{i}@test.com", nickname=f"Member{tag}{i}", password="StrongPass123",
                )
                ClanMembership.objects.create(clan=clan, user=member, role=ClanMembership.Role.MEMBER)

    def _auth(self, user):
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_leader_can_challenge_another_clan(self):
        self._auth(self.leader_a)
        response = self.client.post(f"/api/v1/clans/{self.clan_b.id}/challenge/")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            ClanChallenge.objects.filter(
                challenger_clan=self.clan_a, opponent_clan=self.clan_b, status=ClanChallenge.Status.PENDING
            ).exists()
        )

    def test_non_leader_cannot_challenge(self):
        member = User.objects.get(nickname="MemberA0")
        self._auth(member)
        response = self.client.post(f"/api/v1/clans/{self.clan_b.id}/challenge/")
        self.assertEqual(response.status_code, 403)

    def test_accepting_challenge_forms_a_real_5v5_match(self):
        self._auth(self.leader_a)
        challenge_response = self.client.post(f"/api/v1/clans/{self.clan_b.id}/challenge/")
        challenge_id = challenge_response.json()["id"]

        self._auth(self.leader_b)
        accept_response = self.client.post(f"/api/v1/clan-challenges/{challenge_id}/accept/")
        self.assertEqual(accept_response.status_code, 200)
        match_id = accept_response.json()["matchId"]

        match = Match.objects.get(pk=match_id)
        self.assertEqual(match.game_mode, "Clan War 5v5")
        self.assertEqual(MatchParticipant.objects.filter(match=match).count(), 10)
        self.assertEqual(MatchParticipant.objects.filter(match=match, team=Match.Team.A).count(), 5)
        self.assertEqual(MatchParticipant.objects.filter(match=match, team=Match.Team.B).count(), 5)

        challenge = ClanChallenge.objects.get(pk=challenge_id)
        self.assertEqual(challenge.status, ClanChallenge.Status.ACCEPTED)
        self.assertEqual(challenge.resulting_match_id, match.id)

    def test_challenger_cannot_accept_own_challenge(self):
        self._auth(self.leader_a)
        challenge_response = self.client.post(f"/api/v1/clans/{self.clan_b.id}/challenge/")
        challenge_id = challenge_response.json()["id"]

        # leader_a (challenger) tries to accept — only the opponent's leader may.
        accept_response = self.client.post(f"/api/v1/clan-challenges/{challenge_id}/accept/")
        self.assertEqual(accept_response.status_code, 403)

    def test_opponent_can_decline_challenge(self):
        self._auth(self.leader_a)
        challenge_response = self.client.post(f"/api/v1/clans/{self.clan_b.id}/challenge/")
        challenge_id = challenge_response.json()["id"]

        self._auth(self.leader_b)
        decline_response = self.client.post(f"/api/v1/clan-challenges/{challenge_id}/decline/")
        self.assertEqual(decline_response.status_code, 200)
        self.assertEqual(
            ClanChallenge.objects.get(pk=challenge_id).status, ClanChallenge.Status.DECLINED
        )

    def test_cannot_accept_when_a_clan_has_fewer_than_5_members(self):
        small_clan = Clan.objects.create(name="TinyClan", tag="TINY", owner=self.leader_a)
        # leader_a already leads clan_a — swap ownership isn't needed; use a
        # fresh leader for the understaffed clan instead.
        tiny_leader = User.objects.create_user(
            email="tinyleader@test.com", nickname="TinyLeader", password="StrongPass123", is_premium=True,
        )
        small_clan.owner = tiny_leader
        small_clan.save(update_fields=["owner"])
        ClanMembership.objects.create(clan=small_clan, user=tiny_leader, role=ClanMembership.Role.LEADER)

        self._auth(tiny_leader)
        challenge_response = self.client.post(f"/api/v1/clans/{self.clan_b.id}/challenge/")
        challenge_id = challenge_response.json()["id"]

        self._auth(self.leader_b)
        accept_response = self.client.post(f"/api/v1/clan-challenges/{challenge_id}/accept/")
        self.assertEqual(accept_response.status_code, 400)
