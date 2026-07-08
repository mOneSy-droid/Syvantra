from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User

from .models import Clan, ClanMembership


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

        leave_response = self.client.post(f"/api/v1/clans/{clan.id}/leave/")
        self.assertEqual(leave_response.status_code, 200)
