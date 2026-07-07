from rest_framework import serializers

from .models import SiteBanner


class SiteBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteBanner
        fields = ["id", "image", "title", "subtitle", "link_url", "display_order"]
