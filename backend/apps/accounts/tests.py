import base64
from datetime import timedelta

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import BannedNickname, User
from .validators import validate_nickname

# Smallest possible valid PNG (1x1 transparent pixel) — enough for
# ImageField's Pillow-backed content validation without a real asset.
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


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
            url, {"nickname": "LoginUser", "password": "StrongPass123"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)

    def test_login_wrong_password(self):
        url = reverse("auth-login")
        response = self.client.post(
            url, {"nickname": "LoginUser", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, 401)

    def test_me_requires_auth(self):
        url = reverse("auth-me")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 401)

    def test_me_returns_profile_shape(self):
        login_resp = self.client.post(
            reverse("auth-login"),
            {"nickname": "LoginUser", "password": "StrongPass123"},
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

    def _authed_client(self):
        login_resp = self.client.post(
            reverse("auth-login"), {"nickname": "LoginUser", "password": "StrongPass123"}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_resp.data['token']}")

    def test_can_set_own_steam_id(self):
        self._authed_client()
        response = self.client.patch(reverse("auth-me"), {"steam_id": "76561198012345678"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.steam_id, "76561198012345678")

    def test_rejects_non_numeric_steam_id(self):
        self._authed_client()
        response = self.client.patch(reverse("auth-me"), {"steam_id": "not-a-steam-id"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_cannot_self_grant_premium_via_me_endpoint(self):
        self._authed_client()
        response = self.client.patch(reverse("auth-me"), {"is_premium": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_premium)

    def test_public_profile_never_exposes_steam_id(self):
        self.user.steam_id = "76561198012345678"
        self.user.save(update_fields=["steam_id"])
        response = self.client.get(reverse("public-profile", kwargs={"nickname": "LoginUser"}))
        self.assertNotIn("steamId", response.json())


class I18nTests(APITestCase):
    """Spec §19 (ko'p tillilik uz/ru/en) — backend slice: Accept-Language
    drives translated error strings; a known user's stored
    preferred_language overrides it for the rest of that login request."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="i18n@test.com", nickname="I18nUser", password="StrongPass123"
        )

    def test_default_locale_returns_original_uzbek_text(self):
        response = self.client.post(
            reverse("auth-login"), {"nickname": "I18nUser", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.json()["detail"], "Nickname yoki parol noto'g'ri.")

    def test_accept_language_ru_translates_error(self):
        response = self.client.post(
            reverse("auth-login"), {"nickname": "I18nUser", "password": "wrong"},
            format="json", HTTP_ACCEPT_LANGUAGE="ru",
        )
        self.assertEqual(response.json()["detail"], "Неверный никнейм или пароль.")

    def test_accept_language_en_translates_error(self):
        response = self.client.post(
            reverse("auth-login"), {"nickname": "I18nUser", "password": "wrong"},
            format="json", HTTP_ACCEPT_LANGUAGE="en",
        )
        self.assertEqual(response.json()["detail"], "Incorrect nickname or password.")

    def test_authenticated_users_preferred_language_overrides_header(self):
        self.user.preferred_language = User.Language.RUSSIAN
        self.user.save(update_fields=["preferred_language"])
        TOTPDevice.objects.create(user=self.user, name="test-totp", confirmed=True)

        # No Accept-Language header at all — the post-auth message should
        # still come back in Russian, driven by the stored DB preference.
        response = self.client.post(
            reverse("auth-login"), {"nickname": "I18nUser", "password": "StrongPass123"}, format="json"
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Требуется код двухфакторной аутентификации.")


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
    """Admin 2FA is off by default (settings.ADMIN_2FA_REQUIRED=False) for a
    plain nickname+password /control-panel/ login. enroll_admin_2fa still
    works regardless — it's the out-of-band bootstrap so that flipping
    ADMIN_2FA_REQUIRED=True later doesn't lock out an existing staff user
    (OTPAdminSite requires a confirmed device to ever verify)."""

    def test_command_creates_confirmed_totp_device(self):
        from django_otp.plugins.otp_totp.models import TOTPDevice

        User.objects.create_superuser(email="boss@test.com", nickname="Boss", password="StrongPass123")
        call_command("enroll_admin_2fa", "boss@test.com")

        device = TOTPDevice.objects.filter(user__email="boss@test.com").first()
        self.assertIsNotNone(device)
        self.assertTrue(device.confirmed)

    def test_admin_2fa_disabled_by_default(self):
        from django.conf import settings
        from django.contrib import admin
        from django_otp.admin import OTPAdminSite

        self.assertFalse(settings.ADMIN_2FA_REQUIRED)
        self.assertNotIsInstance(admin.site, OTPAdminSite)

    def test_staff_can_access_admin_index_without_otp(self):
        staff = User.objects.create_user(
            email="staffuser@test.com", nickname="StaffUser", password="StrongPass123", is_staff=True
        )
        self.client.force_login(staff)
        response = self.client.get("/control-panel/")
        self.assertEqual(response.status_code, 200)

    def test_otp_admin_site_would_reject_unverified_staff_if_enabled(self):
        """Exercises OTPAdminSite's has_permission logic directly (without
        globally toggling admin.site mid-suite) so the enforcement code
        itself stays covered even while off by default."""
        from django.test import RequestFactory
        from django_otp.admin import OTPAdminSite
        from django_otp.middleware import OTPMiddleware

        staff = User.objects.create_user(
            email="unverified@test.com", nickname="Unverified", password="StrongPass123", is_staff=True
        )
        request = RequestFactory().get("/control-panel/")
        request.session = {}
        middleware = OTPMiddleware(get_response=lambda r: None)
        request.user = middleware._verify_user(request, staff)

        otp_site = OTPAdminSite("otpadmin_test")
        self.assertFalse(otp_site.has_permission(request))


class ProfileEditTests(APITestCase):
    """PATCH /auth/me/profile-edit/ — nickname + avatar self-edit, once
    every 30 days (spec: "1 oyda 1 marta o'zgartira olsin")."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="editme@test.com", nickname="OriginalNick", password="StrongPass123",
        )
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_can_change_nickname_when_never_edited_before(self):
        response = self.client.patch(
            reverse("auth-me-profile-edit"), {"nickname": "NewNickname"}, format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "NewNickname")
        self.assertIsNotNone(self.user.last_profile_edit_at)

    def test_can_upload_avatar(self):
        avatar = SimpleUploadedFile("avatar.png", TINY_PNG, content_type="image/png")
        response = self.client.patch(
            reverse("auth-me-profile-edit"), {"avatar": avatar}, format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(bool(self.user.avatar))
        self.assertIn(self.user.avatar.url, response.json()["avatarUrl"])

    def test_second_edit_within_30_days_is_rejected(self):
        first = self.client.patch(
            reverse("auth-me-profile-edit"), {"nickname": "FirstChange"}, format="multipart",
        )
        self.assertEqual(first.status_code, 200)

        second = self.client.patch(
            reverse("auth-me-profile-edit"), {"nickname": "SecondChange"}, format="multipart",
        )
        self.assertEqual(second.status_code, 429)
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "FirstChange")

    def test_edit_allowed_again_after_30_days(self):
        self.user.last_profile_edit_at = timezone.now() - timedelta(days=31)
        self.user.save(update_fields=["last_profile_edit_at"])

        response = self.client.patch(
            reverse("auth-me-profile-edit"), {"nickname": "AfterCooldown"}, format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "AfterCooldown")

    def test_rejects_nickname_already_taken(self):
        User.objects.create_user(email="other@test.com", nickname="TakenNick", password="StrongPass123")
        response = self.client.patch(
            reverse("auth-me-profile-edit"), {"nickname": "TakenNick"}, format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_empty_payload(self):
        response = self.client.patch(reverse("auth-me-profile-edit"), {}, format="multipart")
        self.assertEqual(response.status_code, 400)
