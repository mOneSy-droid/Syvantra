from django.core.cache import cache
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import BannedNickname, User
from .validators import validate_nickname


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


class BannedNicknameAdminManagedTests(APITestCase):
    """Spec §15.4: the blacklist must be moderator-editable at runtime, not
    a hardcoded list requiring a code deploy."""

    def setUp(self):
        cache.clear()

    def test_seed_migration_populated_default_words(self):
        self.assertTrue(BannedNickname.objects.filter(word="admin").exists())

    def test_word_added_via_model_is_immediately_rejected(self):
        BannedNickname.objects.create(word="ToxicWord")
        with self.assertRaises(Exception):
            validate_nickname("ToxicWord")

    def test_removing_word_immediately_allows_it_again(self):
        banned = BannedNickname.objects.create(word="TempBan")
        with self.assertRaises(Exception):
            validate_nickname("TempBan")
        banned.delete()
        validate_nickname("TempBan")  # should not raise

    def test_register_endpoint_rejects_admin_manageable_word(self):
        BannedNickname.objects.create(word="cheater123")
        response = self.client.post(
            reverse("auth-register"),
            {"email": "x@test.com", "password": "StrongPass123", "nickname": "cheater123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class Admin2FABootstrapTests(APITestCase):
    """Spec §9: 2FA mandatory for admin login. enroll_admin_2fa is the
    out-of-band bootstrap so a fresh superuser isn't locked out by
    OTPAdminSite (which requires a confirmed device to ever verify)."""

    def test_command_creates_confirmed_totp_device(self):
        from django_otp.plugins.otp_totp.models import TOTPDevice

        User.objects.create_superuser(email="boss@test.com", nickname="Boss", password="StrongPass123")
        call_command("enroll_admin_2fa", "boss@test.com")

        device = TOTPDevice.objects.filter(user__email="boss@test.com").first()
        self.assertIsNotNone(device)
        self.assertTrue(device.confirmed)

    def test_admin_site_is_otp_protected(self):
        from django.contrib import admin
        from django_otp.admin import OTPAdminSite

        self.assertIsInstance(admin.site, OTPAdminSite)

    def test_unverified_staff_cannot_access_admin_index(self):
        staff = User.objects.create_user(
            email="unverified@test.com", nickname="Unverified", password="StrongPass123", is_staff=True
        )
        self.client.force_login(staff)
        response = self.client.get("/control-panel/")
        # OTPAdminSite treats an unverified user as non-staff: redirected to login, not 200.
        self.assertNotEqual(response.status_code, 200)
