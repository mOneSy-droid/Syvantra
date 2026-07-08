from rest_framework import serializers

from .models import Highlight, Match, MatchParticipant
from .services import compute_user_stats


class HighlightSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source="user.nickname", read_only=True, default=None)
    match_map_name = serializers.CharField(source="match.map_name", read_only=True)

    class Meta:
        model = Highlight
        fields = [
            "id", "match", "match_map_name", "user", "nickname",
            "highlight_type", "description", "clip_url", "created_at",
        ]


class MatchHistoryItemSerializer(serializers.Serializer):
    """Shapes onto src/types.ts MatchHistoryItem. Instance is a
    MatchParticipant (the requesting user's row), not the Match itself,
    since kills/deaths/assists/eloDiff are per-player."""

    id = serializers.SerializerMethodField()
    game_mode = serializers.SerializerMethodField()
    map_name = serializers.SerializerMethodField()
    result = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    kills = serializers.IntegerField()
    deaths = serializers.IntegerField()
    assists = serializers.IntegerField()
    kd = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()
    elo_diff = serializers.SerializerMethodField()

    def get_id(self, obj):
        return str(obj.match_id)

    def get_game_mode(self, obj):
        return obj.match.game_mode

    def get_map_name(self, obj):
        return obj.match.map_name

    def get_result(self, obj):
        return "win" if obj.team == obj.match.winner_team else "loss"

    def get_score(self, obj):
        if obj.team == Match.Team.A:
            return f"{obj.match.team_a_score}-{obj.match.team_b_score}"
        return f"{obj.match.team_b_score}-{obj.match.team_a_score}"

    def get_kd(self, obj):
        return obj.kd

    def get_date(self, obj):
        moment = obj.match.ended_at or obj.match.started_at or obj.match.created_at
        return moment.strftime("%Y-%m-%d %H:%M")

    def get_elo_diff(self, obj):
        if obj.elo_before is None or obj.elo_after is None:
            return 0
        return obj.elo_after - obj.elo_before


class MatchTeamPlayerSerializer(serializers.Serializer):
    nickname = serializers.SerializerMethodField()
    elo = serializers.SerializerMethodField()
    kills = serializers.IntegerField()
    deaths = serializers.IntegerField()
    assists = serializers.IntegerField()
    adr = serializers.FloatField()

    def get_nickname(self, obj):
        return obj.user.nickname if obj.user_id else "Bot"

    def get_elo(self, obj):
        return obj.user.elo_rating if obj.user_id else 0


class MatchDetailSerializer(serializers.Serializer):
    """Shapes onto src/types.ts MatchDetailItem. Instance is a Match;
    `result`/`eloChange` are computed relative to request.user (falls back
    to team A's perspective for anonymous/spectator requests)."""

    id = serializers.SerializerMethodField()
    game_mode = serializers.CharField()
    map_name = serializers.CharField()
    result = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()
    duration = serializers.SerializerMethodField()
    elo_change = serializers.SerializerMethodField()
    team_a = serializers.SerializerMethodField()
    team_b = serializers.SerializerMethodField()

    def get_id(self, obj):
        return str(obj.pk)

    def _requesting_participant(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        return next((p for p in obj.participants.all() if p.user_id == request.user.id), None)

    def get_result(self, obj):
        participant = self._requesting_participant(obj)
        team = participant.team if participant else Match.Team.A
        return "win" if team == obj.winner_team else "loss"

    def get_score(self, obj):
        return f"{obj.team_a_score}-{obj.team_b_score}"

    def get_date(self, obj):
        moment = obj.ended_at or obj.started_at or obj.created_at
        return moment.strftime("%Y-%m-%d %H:%M")

    def get_duration(self, obj):
        minutes = obj.duration_minutes
        return f"{minutes} mins" if minutes is not None else "N/A"

    def get_elo_change(self, obj):
        participant = self._requesting_participant(obj)
        if not participant or participant.elo_before is None or participant.elo_after is None:
            return 0
        return participant.elo_after - participant.elo_before

    def get_team_a(self, obj):
        return MatchTeamPlayerSerializer(
            [p for p in obj.participants.all() if p.team == Match.Team.A], many=True
        ).data

    def get_team_b(self, obj):
        return MatchTeamPlayerSerializer(
            [p for p in obj.participants.all() if p.team == Match.Team.B], many=True
        ).data


class LeaderboardItemSerializer(serializers.Serializer):
    """Shapes onto src/types.ts LeaderboardItem. Instance is a User;
    `rank` and `is_current_user` are injected by the view (rank depends on
    position within the full ordering, not just this page)."""

    rank = serializers.IntegerField()
    nickname = serializers.CharField()
    elo = serializers.IntegerField(source="elo_rating")
    win_rate = serializers.SerializerMethodField()
    kd_ratio = serializers.SerializerMethodField()
    matches_played = serializers.IntegerField()
    country = serializers.CharField()
    is_current_user = serializers.SerializerMethodField()

    def get_win_rate(self, obj):
        return compute_user_stats(obj)["win_rate"]

    def get_kd_ratio(self, obj):
        return compute_user_stats(obj)["kd_ratio"]

    def get_is_current_user(self, obj):
        request = self.context.get("request")
        return bool(request and request.user and request.user.is_authenticated and request.user.id == obj.id)
