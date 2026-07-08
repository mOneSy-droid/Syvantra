from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import SiteBanner, Sponsor
from .services import CACHE_KEY, SPONSOR_CACHE_KEY


class BannerApiTests(APITestCase):
    def _make_banner(self, **kwargs):
        image = SimpleUploadedFile("banner.jpg", b"fake-image-bytes", content_type="image/jpeg")
        defaults = {"title": "Test Banner", "image": image, "is_active": True}
        defaults.update(kwargs)
        return SiteBanner.objects.create(**defaults)

    def setUp(self):
        cache.delete(CACHE_KEY)

    def test_inactive_banner_not_returned(self):
        self._make_banner(is_active=False)
        response = self.client.get(reverse("banners-active"))
        self.assertEqual(response.data, [])

    def test_active_banner_returned(self):
        self._make_banner(title="Live Banner")
        response = self.client.get(reverse("banners-active"))
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Live Banner")

    def test_cache_invalidated_on_save(self):
        response = self.client.get(reverse("banners-active"))
        self.assertEqual(response.data, [])
        self._make_banner(title="New Banner")
        response = self.client.get(reverse("banners-active"))
        self.assertEqual(len(response.data), 1)


class SponsorApiTests(APITestCase):
    def _make_sponsor(self, **kwargs):
        logo = SimpleUploadedFile("logo.jpg", b"fake-logo-bytes", content_type="image/jpeg")
        defaults = {"name": "Test Sponsor", "logo": logo, "is_active": True}
        defaults.update(kwargs)
        return Sponsor.objects.create(**defaults)

    def setUp(self):
        cache.delete(SPONSOR_CACHE_KEY)

    def test_inactive_sponsor_not_returned(self):
        self._make_sponsor(is_active=False)
        response = self.client.get(reverse("sponsors-active"))
        self.assertEqual(response.data, [])

    def test_active_sponsor_returned(self):
        self._make_sponsor(name="Live Sponsor", tier=Sponsor.Tier.GOLD)
        response = self.client.get(reverse("sponsors-active"))
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "Live Sponsor")
        self.assertEqual(response.data[0]["tier"], "gold")

    def test_cache_invalidated_on_save(self):
        response = self.client.get(reverse("sponsors-active"))
        self.assertEqual(response.data, [])
        self._make_sponsor(name="New Sponsor")
        response = self.client.get(reverse("sponsors-active"))
        self.assertEqual(len(response.data), 1)
