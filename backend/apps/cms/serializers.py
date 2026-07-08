from rest_framework import serializers

from .models import SiteBanner, Sponsor


class SiteBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteBanner
        fields = ["id", "image", "title", "subtitle", "link_url", "display_order"]


class SponsorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sponsor
        fields = ["id", "name", "logo", "website_url", "tier", "display_order"]
