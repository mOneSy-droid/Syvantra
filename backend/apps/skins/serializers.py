from rest_framework import serializers

from .models import UserSkinSelection, WeaponSkin


class WeaponSkinSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeaponSkin
        fields = ["id", "weapon_classname", "name", "paint_kit_id", "image_url", "display_order"]


class UserSkinSelectionSerializer(serializers.ModelSerializer):
    skin_detail = WeaponSkinSerializer(source="skin", read_only=True)

    class Meta:
        model = UserSkinSelection
        fields = ["weapon_classname", "skin", "skin_detail", "updated_at"]
