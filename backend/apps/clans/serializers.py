from rest_framework import serializers

from .models import Clan, ClanChallenge, ClanJoinRequest, ClanMembership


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


class ClanJoinRequestSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source="user.nickname", read_only=True)
    elo = serializers.IntegerField(source="user.elo_rating", read_only=True)
    clan_tag = serializers.CharField(source="clan.tag", read_only=True)
    clan_name = serializers.CharField(source="clan.name", read_only=True)

    class Meta:
        model = ClanJoinRequest
        fields = ["id", "clan", "clan_tag", "clan_name", "user", "nickname", "elo", "status", "created_at"]
        read_only_fields = ["user", "status"]


class ClanChallengeSerializer(serializers.ModelSerializer):
    challenger_tag = serializers.CharField(source="challenger_clan.tag", read_only=True)
    challenger_name = serializers.CharField(source="challenger_clan.name", read_only=True)
    opponent_tag = serializers.CharField(source="opponent_clan.tag", read_only=True)
    opponent_name = serializers.CharField(source="opponent_clan.name", read_only=True)

    class Meta:
        model = ClanChallenge
        fields = [
            "id", "challenger_clan", "challenger_tag", "challenger_name",
            "opponent_clan", "opponent_tag", "opponent_name",
            "status", "created_at", "resulting_match",
        ]
        read_only_fields = ["status", "resulting_match"]
