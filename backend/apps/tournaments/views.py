from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import BracketMatch, Tournament, TournamentRegistration
from .serializers import BracketMatchSerializer, TournamentRegistrationSerializer, TournamentSerializer
from .services import generate_single_elimination_bracket


class TournamentViewSet(viewsets.ModelViewSet):
    queryset = Tournament.objects.all()
    serializer_class = TournamentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    @action(detail=True, methods=["post"])
    def register(self, request, pk=None):
        tournament = self.get_object()
        clan_id = request.data.get("clan")
        serializer = TournamentRegistrationSerializer(data={
            "tournament": tournament.id,
            "clan": clan_id,
            "solo_user": None if clan_id else request.user.id,
        })
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=201)

    @action(detail=True, methods=["get"])
    def bracket(self, request, pk=None):
        tournament = self.get_object()
        matches = tournament.bracket_matches.select_related("team_a", "team_b", "winner")
        return Response(BracketMatchSerializer(matches, many=True).data)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAdminUser])
    def generate_bracket(self, request, pk=None):
        tournament = self.get_object()
        try:
            matches = generate_single_elimination_bracket(tournament)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(BracketMatchSerializer(matches, many=True).data, status=201)
