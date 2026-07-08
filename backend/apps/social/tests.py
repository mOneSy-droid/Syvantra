from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User

from .models import Friendship, Party, PartyMembership
from .services import (
    SocialError,
    are_friends,
    create_party,
    invite_to_party,
    kick_from_party,
    leave_party,
    respond_to_friend_request,
    send_friend_request,
)


def _auth(client, user):
    token = str(RefreshToken.for_user(user).access_token)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")


class FriendshipServiceTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(email="alice@test.com", nickname="Alice", password="StrongPass123")
        self.bob = User.objects.create_user(email="bob@test.com", nickname="Bob", password="StrongPass123")

    def test_cannot_friend_request_self(self):
        with self.assertRaises(SocialError):
            send_friend_request(self.alice, self.alice)

    def test_duplicate_request_raises(self):
        send_friend_request(self.alice, self.bob)
        with self.assertRaises(SocialError):
            send_friend_request(self.alice, self.bob)
        with self.assertRaises(SocialError):
            send_friend_request(self.bob, self.alice)  # reverse direction also blocked

    def test_accept_makes_them_friends(self):
        req = send_friend_request(self.alice, self.bob)
        self.assertFalse(are_friends(self.alice, self.bob))
        respond_to_friend_request(req, self.bob, accept=True)
        self.assertTrue(are_friends(self.alice, self.bob))
        self.assertTrue(are_friends(self.bob, self.alice))

    def test_decline_does_not_make_them_friends(self):
        req = send_friend_request(self.alice, self.bob)
        respond_to_friend_request(req, self.bob, accept=False)
        self.assertFalse(are_friends(self.alice, self.bob))

    def test_only_recipient_can_respond(self):
        req = send_friend_request(self.alice, self.bob)
        with self.assertRaises(SocialError):
            respond_to_friend_request(req, self.alice, accept=True)

    def test_cannot_respond_twice(self):
        req = send_friend_request(self.alice, self.bob)
        respond_to_friend_request(req, self.bob, accept=True)
        with self.assertRaises(SocialError):
            respond_to_friend_request(req, self.bob, accept=True)


class PartyServiceTests(TestCase):
    def setUp(self):
        self.leader = User.objects.create_user(email="leader@test.com", nickname="Leader", password="StrongPass123")
        self.friend = User.objects.create_user(email="friend@test.com", nickname="Friend", password="StrongPass123")
        self.stranger = User.objects.create_user(email="stranger@test.com", nickname="Stranger", password="StrongPass123")
        req = send_friend_request(self.leader, self.friend)
        respond_to_friend_request(req, self.friend, accept=True)

    def test_create_party_adds_leader_as_member(self):
        party = create_party(self.leader)
        self.assertEqual(party.member_count, 1)
        self.assertTrue(PartyMembership.objects.filter(party=party, user=self.leader).exists())

    def test_cannot_create_second_party(self):
        create_party(self.leader)
        with self.assertRaises(SocialError):
            create_party(self.leader)

    def test_invite_requires_friendship(self):
        party = create_party(self.leader)
        with self.assertRaises(SocialError):
            invite_to_party(party, self.leader, self.stranger)

    def test_invite_friend_adds_member(self):
        party = create_party(self.leader)
        invite_to_party(party, self.leader, self.friend)
        self.assertEqual(party.member_count, 2)

    def test_only_leader_can_invite(self):
        party = create_party(self.leader)
        invite_to_party(party, self.leader, self.friend)
        other_friend = User.objects.create_user(email="f2@test.com", nickname="F2", password="StrongPass123")
        req = send_friend_request(self.friend, other_friend)
        respond_to_friend_request(req, other_friend, accept=True)
        with self.assertRaises(SocialError):
            invite_to_party(party, self.friend, other_friend)

    def test_party_max_size_enforced(self):
        party = create_party(self.leader)
        for i in range(4):
            member = User.objects.create_user(email=f"m{i}@test.com", nickname=f"M{i}", password="StrongPass123")
            req = send_friend_request(self.leader, member)
            respond_to_friend_request(req, member, accept=True)
            invite_to_party(party, self.leader, member)
        overflow = User.objects.create_user(email="overflow@test.com", nickname="Overflow", password="StrongPass123")
        req = send_friend_request(self.leader, overflow)
        respond_to_friend_request(req, overflow, accept=True)
        with self.assertRaises(SocialError):
            invite_to_party(party, self.leader, overflow)

    def test_leader_leaving_disbands_party(self):
        party = create_party(self.leader)
        invite_to_party(party, self.leader, self.friend)
        leave_party(party, self.leader)
        party.refresh_from_db()
        self.assertEqual(party.status, Party.Status.DISBANDED)
        self.assertEqual(party.member_count, 0)

    def test_member_leaving_keeps_party_open(self):
        party = create_party(self.leader)
        invite_to_party(party, self.leader, self.friend)
        leave_party(party, self.friend)
        party.refresh_from_db()
        self.assertEqual(party.status, Party.Status.OPEN)
        self.assertEqual(party.member_count, 1)

    def test_only_leader_can_kick(self):
        party = create_party(self.leader)
        invite_to_party(party, self.leader, self.friend)
        with self.assertRaises(SocialError):
            kick_from_party(party, self.friend, self.leader)

    def test_leader_can_kick_member(self):
        party = create_party(self.leader)
        invite_to_party(party, self.leader, self.friend)
        kick_from_party(party, self.leader, self.friend)
        self.assertEqual(party.member_count, 1)


class PartyApiTests(APITestCase):
    def setUp(self):
        self.leader = User.objects.create_user(email="leader2@test.com", nickname="Leader2", password="StrongPass123")
        self.friend = User.objects.create_user(email="friend2@test.com", nickname="Friend2", password="StrongPass123")
        req = send_friend_request(self.leader, self.friend)
        respond_to_friend_request(req, self.friend, accept=True)

    def test_create_and_invite_via_api(self):
        _auth(self.client, self.leader)
        create_resp = self.client.post("/api/v1/parties/", {}, format="json")
        self.assertEqual(create_resp.status_code, 201)
        party_id = create_resp.data["id"]

        invite_resp = self.client.post(
            f"/api/v1/parties/{party_id}/invite/", {"nickname": "Friend2"}, format="json"
        )
        self.assertEqual(invite_resp.status_code, 200)
        self.assertEqual(len(invite_resp.data["members"]), 2)

    def test_friend_request_lifecycle_via_api(self):
        stranger = User.objects.create_user(email="s2@test.com", nickname="Stranger2", password="StrongPass123")
        _auth(self.client, self.leader)
        send_resp = self.client.post("/api/v1/friends/requests/", {"nickname": "Stranger2"}, format="json")
        self.assertEqual(send_resp.status_code, 201)
        friendship_id = send_resp.data["id"]

        _auth(self.client, stranger)
        respond_resp = self.client.post(
            f"/api/v1/friends/requests/{friendship_id}/respond/", {"accept": True}, format="json"
        )
        self.assertEqual(respond_resp.status_code, 200)

        list_resp = self.client.get("/api/v1/friends/")
        self.assertEqual(len(list_resp.data), 1)
