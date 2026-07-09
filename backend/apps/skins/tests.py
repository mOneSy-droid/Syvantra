from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User

from .models import UserSkinSelection, WeaponSkin
from .services import get_loadout_for_steam_id


def _auth(client, user):
    token = str(RefreshToken.for_user(user).access_token)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")


class GetLoadoutForSteamIdTests(TestCase):
    def setUp(self):
        self.skin = WeaponSkin.objects.create(weapon_classname="weapon_ak47", name="AK-47 | Redline", paint_kit_id=282)

    def test_no_matching_user_returns_empty(self):
        result = get_loadout_for_steam_id("76561198000000000")
        self.assertEqual(result, {"is_premium": False, "selections": []})

    def test_matching_but_non_premium_user_returns_empty(self):
        User.objects.create_user(
            email="free@test.com", nickname="FreeSkin", password="StrongPass123",
            steam_id="76561198000000001",
        )
        result = get_loadout_for_steam_id("76561198000000001")
        self.assertEqual(result, {"is_premium": False, "selections": []})

    def test_premium_user_with_selection_returns_loadout(self):
        user = User.objects.create_user(
            email="prem@test.com", nickname="PremSkin", password="StrongPass123",
            steam_id="76561198000000002", is_premium=True,
        )
        UserSkinSelection.objects.create(user=user, weapon_classname="weapon_ak47", skin=self.skin)
        result = get_loadout_for_steam_id("76561198000000002")
        self.assertTrue(result["is_premium"])
        self.assertEqual(result["selections"][0]["paint_kit_id"], 282)
        self.assertEqual(result["selections"][0]["weapon_classname"], "weapon_ak47")


class SkinCatalogApiTests(APITestCase):
    def setUp(self):
        # Global AnonRateThrottle's cache-backed counter persists across
        # the whole test *process* (not just this class) — clear it so
        # earlier anonymous-endpoint tests elsewhere in the suite can't
        # exhaust the quota before these run (same pattern already used in
        # apps.accounts.tests.LoginTests.setUp).
        cache.clear()
        # The 0002 data migration seeds a starter catalog into this same
        # table — start from a clean pool so these counts are deterministic
        # (same fix as apps.maps.tests's MapPool isolation issue).
        WeaponSkin.objects.all().delete()

    def test_catalog_is_public(self):
        WeaponSkin.objects.create(weapon_classname="weapon_awp", name="AWP | Asiimov", paint_kit_id=279)
        response = self.client.get(reverse("skin-catalog"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    def test_inactive_skins_excluded(self):
        WeaponSkin.objects.create(
            weapon_classname="weapon_awp", name="Hidden Skin", paint_kit_id=1, is_active=False
        )
        response = self.client.get(reverse("skin-catalog"))
        self.assertEqual(response.json(), [])


class MySkinSelectionsApiTests(APITestCase):
    def setUp(self):
        self.skin = WeaponSkin.objects.create(weapon_classname="weapon_ak47", name="AK-47 | Redline", paint_kit_id=282)
        self.free_user = User.objects.create_user(email="f@test.com", nickname="FreeUser2", password="StrongPass123")
        self.premium_user = User.objects.create_user(
            email="p@test.com", nickname="PremUser2", password="StrongPass123", is_premium=True,
        )

    def test_free_user_gets_403_on_list(self):
        _auth(self.client, self.free_user)
        response = self.client.get(reverse("skin-my-selections"))
        self.assertEqual(response.status_code, 403)

    def test_free_user_gets_403_on_set(self):
        _auth(self.client, self.free_user)
        response = self.client.put(
            reverse("skin-set-selection", kwargs={"weapon_classname": "weapon_ak47"}),
            {"skin": self.skin.id}, format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_premium_user_can_set_and_list_selection(self):
        _auth(self.client, self.premium_user)
        set_resp = self.client.put(
            reverse("skin-set-selection", kwargs={"weapon_classname": "weapon_ak47"}),
            {"skin": self.skin.id}, format="json",
        )
        self.assertEqual(set_resp.status_code, 200)

        list_resp = self.client.get(reverse("skin-my-selections"))
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()), 1)
        self.assertEqual(list_resp.json()[0]["weaponClassname"], "weapon_ak47")

    def test_setting_again_updates_rather_than_duplicates(self):
        other_skin = WeaponSkin.objects.create(
            weapon_classname="weapon_ak47", name="AK-47 | Fire Serpent", paint_kit_id=181
        )
        _auth(self.client, self.premium_user)
        self.client.put(
            reverse("skin-set-selection", kwargs={"weapon_classname": "weapon_ak47"}),
            {"skin": self.skin.id}, format="json",
        )
        self.client.put(
            reverse("skin-set-selection", kwargs={"weapon_classname": "weapon_ak47"}),
            {"skin": other_skin.id}, format="json",
        )
        self.assertEqual(UserSkinSelection.objects.filter(user=self.premium_user).count(), 1)
        self.assertEqual(
            UserSkinSelection.objects.get(user=self.premium_user).skin_id, other_skin.id
        )


class LoadoutApiTests(APITestCase):
    def setUp(self):
        cache.clear()  # see SkinCatalogApiTests.setUp — anon throttle leakage across the suite
        self.skin = WeaponSkin.objects.create(weapon_classname="weapon_ak47", name="AK-47 | Redline", paint_kit_id=282)
        self.user = User.objects.create_user(
            email="p2@test.com", nickname="PremUser3", password="StrongPass123",
            is_premium=True, steam_id="76561198000000099",
        )
        UserSkinSelection.objects.create(user=self.user, weapon_classname="weapon_ak47", skin=self.skin)

    def test_returns_501_when_unconfigured(self):
        response = self.client.get(
            reverse("skin-loadout", kwargs={"steam_id": "76561198000000099"}),
            HTTP_X_SKIN_API_KEY="whatever",
        )
        self.assertEqual(response.status_code, 501)

    @override_settings(SKIN_LOOKUP_API_KEY="test-secret-key")
    def test_returns_403_with_wrong_key(self):
        response = self.client.get(
            reverse("skin-loadout", kwargs={"steam_id": "76561198000000099"}),
            HTTP_X_SKIN_API_KEY="wrong-key",
        )
        self.assertEqual(response.status_code, 403)

    @override_settings(SKIN_LOOKUP_API_KEY="test-secret-key")
    def test_returns_loadout_with_correct_key(self):
        response = self.client.get(
            reverse("skin-loadout", kwargs={"steam_id": "76561198000000099"}),
            HTTP_X_SKIN_API_KEY="test-secret-key",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["isPremium"])
        self.assertEqual(body["selections"][0]["weaponClassname"], "weapon_ak47")
        self.assertEqual(body["selections"][0]["paintKitId"], 282)

    @override_settings(SKIN_LOOKUP_API_KEY="test-secret-key")
    def test_unknown_steam_id_returns_empty_not_error(self):
        response = self.client.get(
            reverse("skin-loadout", kwargs={"steam_id": "00000000000000000"}),
            HTTP_X_SKIN_API_KEY="test-secret-key",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["isPremium"])
