from rest_framework import generics, permissions
from rest_framework.response import Response

from apps.accounts.models import User
from apps.core.pagination import TotalPagesPagination

from .models import Highlight, Match, MatchParticipant
from .serializers import (
    HighlightSerializer,
    LeaderboardItemSerializer,
    MatchDetailSerializer,
    MatchHistoryItemSerializer,
)
from .services import get_cached_leaderboard_user_ids, user_rank


class MatchHistoryView(generics.ListAPIView):
    """GET /api/v1/matches/history/ (aliased at /matches/ for the frontend
    client's original path guess) — current user's own match history."""

    serializer_class = MatchHistoryItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = TotalPagesPagination

    def get_queryset(self):
        return (
            MatchParticipant.objects.filter(
                user=self.request.user, match__status=Match.Status.COMPLETED
            )
            .select_related("match")
            .order_by("-match__ended_at", "-match_id")
        )


class MatchHighlightsView(generics.ListAPIView):
    """GET /api/v1/matches/{id}/highlights/ — public read, same visibility
    as spectating/overlay data (see apps.realtime's overlay API docstring).
    Unpaginated: always a small, bounded set tied to one match."""

    serializer_class = HighlightSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Highlight.objects.filter(match_id=self.kwargs["pk"]).select_related("user", "match")


class RecentHighlightsView(generics.ListAPIView):
    """GET /api/v1/highlights/recent/ — site-wide feed, newest first."""

    serializer_class = HighlightSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = TotalPagesPagination
    queryset = Highlight.objects.select_related("user", "match").order_by("-created_at")


class MatchDetailView(generics.RetrieveAPIView):
    """GET /api/v1/matches/{id}/detail/ (aliased at /matches/{id}/)."""

    serializer_class = MatchDetailSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = Match.objects.prefetch_related("participants", "participants__user")

    def get_serializer_context(self):
        return {"request": self.request}


class LeaderboardPagination(TotalPagesPagination):
    def get_paginated_response(self, data):
        response = super().get_paginated_response(data)
        request = self.request
        if request and request.user and request.user.is_authenticated:
            response.data["my_rank"] = user_rank(request.user)
        return response


class LeaderboardView(generics.ListAPIView):
    """GET /api/v1/leaderboard/ — top players by ELO. Ordering is served
    from a short-TTL cache (spec §2.3 "materialized view" strategy); rank
    numbers reflect the live full ordering regardless of cache staleness."""

    serializer_class = LeaderboardItemSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = LeaderboardPagination

    def get_serializer_context(self):
        return {"request": self.request}

    def list(self, request, *args, **kwargs):
        ordered_ids = get_cached_leaderboard_user_ids()
        page = self.paginate_queryset(ordered_ids)
        offset = ordered_ids.index(page[0]) if page else 0
        users_by_id = User.objects.in_bulk(page)
        ranked_users = []
        for i, user_id in enumerate(page):
            user = users_by_id.get(user_id)
            if user is None:
                continue
            user.rank = offset + i + 1
            ranked_users.append(user)
        serializer = self.get_serializer(ranked_users, many=True)
        return self.get_paginated_response(serializer.data)
