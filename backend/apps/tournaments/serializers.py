from rest_framework import serializers

from apps.cms.serializers import SponsorSerializer

from .models import BracketMatch, Tournament, TournamentRegistration


class TournamentSerializer(serializers.ModelSerializer):
    registered_count = serializers.ReadOnlyField()
    sponsors = SponsorSerializer(many=True, read_only=True)

    class Meta:
        model = Tournament
        fields = [
            "id", "title", "tournament_type", "start_date", "end_date",
            "entry_fee", "prize_pool", "max_teams", "status", "registered_count", "sponsors",
        ]


class TournamentRegistrationSerializer(serializers.ModelSerializer):
    display_name = serializers.ReadOnlyField()

    class Meta:
        model = TournamentRegistration
        fields = ["id", "tournament", "clan", "solo_user", "seed", "display_name", "registered_at"]
        read_only_fields = ["registered_at"]


class BracketMatchSerializer(serializers.ModelSerializer):
    team_a_name = serializers.SerializerMethodField()
    team_b_name = serializers.SerializerMethodField()

    class Meta:
        model = BracketMatch
        fields = [
            "id", "round_number", "slot_number", "team_a", "team_a_name",
            "team_b", "team_b_name", "match", "winner",
        ]

    def get_team_a_name(self, obj):
        return obj.team_a.display_name if obj.team_a_id else None

    def get_team_b_name(self, obj):
        return obj.team_b.display_name if obj.team_b_id else None
