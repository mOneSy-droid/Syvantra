from django.shortcuts import get_object_or_404, render
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.matches.models import Match


class OverlayMatchDataView(APIView):
    """GET /api/v1/overlay/matches/{id}/ — streamer overlay API (spec:
    "Streamer overlay API"). Public/no-auth, same visibility as
    SpectatorConsumer's win-probability push ("Anyone can watch (spectating
    is public)") — an OBS Browser Source can't attach a JWT header anyway.
    Shaped for a third-party overlay tool or apps.realtime's own embed
    template (see overlay_embed_view below) to poll.
    """

    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        match = get_object_or_404(Match.objects.prefetch_related("participants__user"), pk=pk)
        latest_snapshot = match.win_probability_snapshots.order_by("-round_number").first()

        participants = [
            {
                "nickname": p.user.nickname if p.user_id else "Bot",
                "team": p.team,
                "kills": p.kills,
                "deaths": p.deaths,
                "assists": p.assists,
                "adr": p.adr,
                "level": p.user.level if p.user_id else None,
            }
            for p in match.participants.all()
        ]

        return Response({
            "match_id": match.id,
            "map_name": match.map_name,
            "game_mode": match.game_mode,
            "status": match.status,
            "team_a_score": match.team_a_score,
            "team_b_score": match.team_b_score,
            "win_probability": {
                "round_number": latest_snapshot.round_number,
                "team_a_probability": latest_snapshot.team_a_probability,
            } if latest_snapshot else None,
            "participants": participants,
        })


def overlay_embed_view(request, pk):
    """GET /api/v1/overlay/matches/{id}/embed/ — a transparent-background
    HTML page a streamer pastes directly into an OBS Browser Source. Plain
    server-rendered template (not part of the React app being replaced) —
    same category as apps.moderation's investigation_report/
    live_monitoring templates; polls OverlayMatchDataView with vanilla JS.
    """
    get_object_or_404(Match, pk=pk)
    return render(request, "realtime/overlay_embed.html", {"match_id": pk})
