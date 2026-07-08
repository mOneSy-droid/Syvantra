from rest_framework import serializers

from .models import Season, SeasonTier, UserSeasonProgress


class SeasonTierSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeasonTier
        fields = ["tier_number", "xp_required", "free_reward_description", "premium_reward_description"]


class SeasonSerializer(serializers.ModelSerializer):
    tiers = SeasonTierSerializer(many=True, read_only=True)

    class Meta:
        model = Season
        fields = ["id", "name", "start_date", "end_date", "is_active", "tiers"]


class UserSeasonProgressSerializer(serializers.ModelSerializer):
    current_tier = serializers.ReadOnlyField()

    class Meta:
        model = UserSeasonProgress
        fields = ["season", "xp", "current_tier", "has_premium_pass"]
