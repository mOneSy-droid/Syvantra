from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class RegistrationTests(APITestCase):
    def setUp(self):
        cache.clear()  # throttle counters live in the cache, not the DB/transaction

    def test_register_success(self):
        url = reverse("auth-register")
        response = self.client.post(
            url,
            {"email": "player1@test.com", "password": "StrongPass123", "nickname": "Player_One"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["user"]["nickname"], "Player_One")

    def test_duplicate_nickname_rejected(self):
        User.objects.create_user(email="a@test.com", nickname="TakenName", password="StrongPass123")
        url = reverse("auth-register")
        response = self.client.post(
            url,
            {"email": "b@test.com", "password": "StrongPass123", "nickname": "TakenName"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_nickname_characters_rejected(self):
        url = reverse("auth-register")
        response = self.client.post(
            url,
            {"email": "c@test.com", "password": "StrongPass123", "nickname": "bad name!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_blacklisted_nickname_rejected(self):
        url = reverse("auth-register")
        response = self.client.post(
            url,
            {"email": "d@test.com", "password": "StrongPass123", "nickname": "admin"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="login@test.com", nickname="LoginUser", password="StrongPass123"
        )

    def test_login_success(self):
        url = reverse("auth-login")
        response = self.client.post(
            url, {"email": "login@test.com", "password": "StrongPass123"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)

    def test_login_wrong_password(self):
        url = reverse("auth-login")
        response = self.client.post(
            url, {"email": "login@test.com", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, 401)

    def test_me_requires_auth(self):
        url = reverse("auth-me")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 401)

    def test_me_returns_profile_shape(self):
        login_resp = self.client.post(
            reverse("auth-login"),
            {"email": "login@test.com", "password": "StrongPass123"},
            format="json",
        )
        token = login_resp.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = self.client.get(reverse("auth-me"))
        self.assertEqual(response.status_code, 200)
        # response.data is DRF's pre-render dict (still snake_case); the
        # camelCase conversion happens in the renderer, so assert against
        # the actual rendered JSON body instead.
        body = response.json()
        for key in ["id", "email", "nickname", "avatarUrl", "country", "clans", "stats", "joinedDate", "isOnline"]:
            self.assertIn(key, body)
        for key in ["elo", "level", "matchesPlayed", "winRate", "kdRatio", "headshotPct", "longestStreak", "trustScore", "rankName"]:
            self.assertIn(key, body["stats"])


class PublicProfileTests(APITestCase):
    def test_public_profile_hides_real_email_and_hardware_id(self):
        User.objects.create_user(
            email="real@secret.com", nickname="PublicPlayer", password="StrongPass123",
            hardware_id="HWID-123",
        )
        url = reverse("public-profile", kwargs={"nickname": "PublicPlayer"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data["email"], "real@secret.com")
        self.assertNotIn("hardwareId", response.data)
        self.assertNotIn("hardware_id", response.data)
