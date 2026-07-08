from rest_framework import serializers

from .models import Friendship, Party, PartyChatMessage, PartyMembership


class FriendshipSerializer(serializers.ModelSerializer):
    from_nickname = serializers.CharField(source="from_user.nickname", read_only=True)
    to_nickname = serializers.CharField(source="to_user.nickname", read_only=True)

    class Meta:
        model = Friendship
        fields = ["id", "from_user", "to_user", "from_nickname", "to_nickname", "status", "created_at"]
        read_only_fields = ["from_user", "status"]


class PartyMembershipSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source="user.nickname", read_only=True)
    elo = serializers.IntegerField(source="user.elo_rating", read_only=True)

    class Meta:
        model = PartyMembership
        fields = ["id", "user", "nickname", "elo", "joined_at"]
        read_only_fields = ["user"]


class PartySerializer(serializers.ModelSerializer):
    members = PartyMembershipSerializer(source="memberships", many=True, read_only=True)
    leader_nickname = serializers.CharField(source="leader.nickname", read_only=True)

    class Meta:
        model = Party
        fields = ["id", "leader", "leader_nickname", "status", "members", "created_at"]
        read_only_fields = ["leader", "status"]


class PartyChatMessageSerializer(serializers.ModelSerializer):
    sender_nickname = serializers.CharField(source="sender.nickname", read_only=True)

    class Meta:
        model = PartyChatMessage
        fields = ["id", "party", "sender", "sender_nickname", "message", "created_at"]
        read_only_fields = ["party", "sender"]
