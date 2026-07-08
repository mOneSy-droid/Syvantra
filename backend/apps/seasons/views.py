from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserSeasonProgress
from .serializers import SeasonSerializer, UserSeasonProgressSerializer
from .services import get_active_season


class ActiveSeasonView(generics.RetrieveAPIView):
    """GET /api/v1/seasons/active/ — public, no active season = 404 (there
    just isn't one right now, not an error)."""

    serializer_class = SeasonSerializer
    permission_classes = [permissions.AllowAny]

    def get_object(self):
        season = get_active_season()
        if season is None:
            from django.http import Http404

            raise Http404("Faol mavsum yo'q.")
        return season


class MySeasonProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        season = get_active_season()
        if season is None:
            return Response({"detail": "Faol mavsum yo'q."}, status=404)
        progress, _ = UserSeasonProgress.objects.get_or_create(season=season, user=request.user)
        return Response(UserSeasonProgressSerializer(progress).data)
