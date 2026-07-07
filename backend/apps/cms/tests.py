from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import SiteBanner
from .services import CACHE_KEY
from django.core.cache import cache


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
