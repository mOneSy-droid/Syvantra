from rest_framework import serializers

from .models import Clan, ClanMembership


class ClanSerializer(serializers.ModelSerializer):
    member_count = serializers.ReadOnlyField()
    average_elo = serializers.ReadOnlyField()
    owner_nickname = serializers.CharField(source="owner.nickname", read_only=True)

    class Meta:
        model = Clan
        fields = [
            "id", "name", "tag", "clan_type", "description", "is_verified",
            "owner", "owner_nickname", "member_count", "average_elo", "created_at",
        ]
        read_only_fields = ["owner", "is_verified"]


class ClanMembershipSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source="user.nickname", read_only=True)
    elo = serializers.IntegerField(source="user.elo_rating", read_only=True)

    class Meta:
        model = ClanMembership
        fields = ["id", "user", "nickname", "elo", "role", "joined_at"]
        read_only_fields = ["user", "role"]
