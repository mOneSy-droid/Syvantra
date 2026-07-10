from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from .models import Clan, ClanChallenge, ClanJoinRequest, ClanMembership
from .serializers import (
    ClanChallengeSerializer,
    ClanJoinRequestSerializer,
    ClanMembershipSerializer,
    ClanSerializer,
)
from .services import form_clan_war_match


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.owner_id == request.user.id


class ClanViewSet(viewsets.ModelViewSet):
    queryset = Clan.objects.select_related("owner").all()
    serializer_class = ClanSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_permissions(self):
        # join/leave/members must not require clan ownership — IsOwnerOrReadOnly
        # is only meant to gate update/destroy on the clan itself.
        if self.action in ("join", "leave", "members", "join_requests", "challenge"):
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    def perform_create(self, serializer):
        # Spec: klan ochish uchun Premium obuna talab qilinadi.
        if not self.request.user.is_premium:
            raise PermissionDenied(_("Klan ochish uchun Premium obuna talab qilinadi."))
        clan = serializer.save(owner=self.request.user)
        ClanMembership.objects.create(clan=clan, user=self.request.user, role=ClanMembership.Role.LEADER)

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        clan = self.get_object()
        serializer = ClanMembershipSerializer(clan.memberships.select_related("user"), many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def join(self, request, pk=None):
        """Joining is now request-based (spec: leader accepts/rejects) —
        this only creates a pending ClanJoinRequest; real membership is
        granted by ClanJoinRequestViewSet.accept."""
        clan = self.get_object()
        if ClanMembership.objects.filter(user=request.user).exists():
            return Response({"detail": "Siz allaqachon bir klanga a'zosiz."}, status=400)
        if ClanJoinRequest.objects.filter(
            clan=clan, user=request.user, status=ClanJoinRequest.Status.PENDING
        ).exists():
            return Response({"detail": "Siz bu klanga allaqachon so'rov yubordingiz."}, status=400)
        join_request = ClanJoinRequest.objects.create(clan=clan, user=request.user)
        return Response(ClanJoinRequestSerializer(join_request).data, status=201)

    @action(detail=True, methods=["get"], url_path="join-requests")
    def join_requests(self, request, pk=None):
        clan = self.get_object()
        if clan.owner_id != request.user.id:
            raise PermissionDenied(_("Faqat klan lideri so'rovlarni ko'ra oladi."))
        qs = clan.join_requests.filter(status=ClanJoinRequest.Status.PENDING).select_related("user")
        return Response(ClanJoinRequestSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def leave(self, request, pk=None):
        clan = self.get_object()
        deleted, _reasons = ClanMembership.objects.filter(clan=clan, user=request.user).delete()
        if not deleted:
            return Response({"detail": "Siz bu klan a'zosi emassiz."}, status=400)
        return Response({"detail": "Klandan chiqdingiz."}, status=200)

    @action(detail=True, methods=["post"])
    def challenge(self, request, pk=None):
        """Challenge another clan to a 5v5 clan war — pk is the opponent
        clan; the challenger clan is resolved from request.user's own
        leadership (a user can only lead the clan they own)."""
        opponent = self.get_object()
        challenger_clan = Clan.objects.filter(owner=request.user).first()
        if challenger_clan is None:
            raise PermissionDenied(_("Faqat klan lideri boshqa klanni chaqira oladi."))
        if challenger_clan.id == opponent.id:
            return Response({"detail": "O'z klaningizga chaqiruv yubora olmaysiz."}, status=400)
        if ClanChallenge.objects.filter(
            challenger_clan=challenger_clan, opponent_clan=opponent, status=ClanChallenge.Status.PENDING
        ).exists():
            return Response({"detail": "Bu klanga allaqachon chaqiruv yuborilgan."}, status=400)
        challenge = ClanChallenge.objects.create(
            challenger_clan=challenger_clan, opponent_clan=opponent, created_by=request.user
        )
        return Response(ClanChallengeSerializer(challenge).data, status=201)


class ClanJoinRequestViewSet(viewsets.GenericViewSet):
    """Accept/reject live here (not nested under /clans/{id}/) since a
    request's own id is enough to look it up, and the clan-leader check is
    done per-object — keeps the URL shape flat instead of a fragile nested
    regex under ClanViewSet."""

    queryset = ClanJoinRequest.objects.select_related("clan", "user")
    serializer_class = ClanJoinRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["get"])
    def mine(self, request):
        qs = self.get_queryset().filter(user=request.user, status=ClanJoinRequest.Status.PENDING)
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        join_request = self.get_object()
        if join_request.clan.owner_id != request.user.id:
            raise PermissionDenied(_("Faqat klan lideri so'rovni qabul qila oladi."))
        if join_request.status != ClanJoinRequest.Status.PENDING:
            return Response({"detail": "So'rov allaqachon ko'rib chiqilgan."}, status=400)

        if ClanMembership.objects.filter(user=join_request.user).exists():
            join_request.status = ClanJoinRequest.Status.REJECTED
            join_request.decided_at = timezone.now()
            join_request.decided_by = request.user
            join_request.save(update_fields=["status", "decided_at", "decided_by"])
            return Response({"detail": "Foydalanuvchi allaqachon boshqa klanga a'zo."}, status=400)

        ClanMembership.objects.create(clan=join_request.clan, user=join_request.user, role=ClanMembership.Role.MEMBER)
        join_request.status = ClanJoinRequest.Status.ACCEPTED
        join_request.decided_at = timezone.now()
        join_request.decided_by = request.user
        join_request.save(update_fields=["status", "decided_at", "decided_by"])

        # A user can only be in one clan — any other pending requests
        # they'd sent elsewhere are now moot.
        ClanJoinRequest.objects.filter(
            user=join_request.user, status=ClanJoinRequest.Status.PENDING
        ).exclude(pk=join_request.pk).update(status=ClanJoinRequest.Status.REJECTED, decided_at=timezone.now())

        return Response({"detail": "So'rov qabul qilindi."})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        join_request = self.get_object()
        if join_request.clan.owner_id != request.user.id:
            raise PermissionDenied(_("Faqat klan lideri so'rovni rad eta oladi."))
        if join_request.status != ClanJoinRequest.Status.PENDING:
            return Response({"detail": "So'rov allaqachon ko'rib chiqilgan."}, status=400)

        join_request.status = ClanJoinRequest.Status.REJECTED
        join_request.decided_at = timezone.now()
        join_request.decided_by = request.user
        join_request.save(update_fields=["status", "decided_at", "decided_by"])
        return Response({"detail": "So'rov rad etildi."})


class ClanChallengeViewSet(viewsets.GenericViewSet):
    """Clan war challenges — mirrors ClanJoinRequestViewSet's shape.
    'mine' returns every challenge (sent or received) for the clan the
    current user leads."""

    queryset = ClanChallenge.objects.select_related("challenger_clan", "opponent_clan")
    serializer_class = ClanChallengeSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["get"])
    def mine(self, request):
        my_clan = Clan.objects.filter(owner=request.user).first()
        if my_clan is None:
            return Response([])
        qs = self.get_queryset().filter(
            models.Q(challenger_clan=my_clan) | models.Q(opponent_clan=my_clan)
        )
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        challenge = self.get_object()
        if challenge.opponent_clan.owner_id != request.user.id:
            raise PermissionDenied(_("Faqat raqib klan lideri chaqiruvni qabul qila oladi."))
        if challenge.status != ClanChallenge.Status.PENDING:
            return Response({"detail": "Chaqiruv allaqachon ko'rib chiqilgan."}, status=400)

        try:
            match = form_clan_war_match(challenge.challenger_clan, challenge.opponent_clan)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)

        challenge.status = ClanChallenge.Status.ACCEPTED
        challenge.decided_at = timezone.now()
        challenge.resulting_match = match
        challenge.save(update_fields=["status", "decided_at", "resulting_match"])

        server = match.assigned_server
        return Response({
            "detail": "Klan urushi boshlandi!",
            "matchId": match.id,
            "mapName": match.map_name,
            "serverHost": server.host if server else None,
            "serverPort": server.port if server else None,
        })

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        challenge = self.get_object()
        if challenge.opponent_clan.owner_id != request.user.id:
            raise PermissionDenied(_("Faqat raqib klan lideri chaqiruvni rad eta oladi."))
        if challenge.status != ClanChallenge.Status.PENDING:
            return Response({"detail": "Chaqiruv allaqachon ko'rib chiqilgan."}, status=400)

        challenge.status = ClanChallenge.Status.DECLINED
        challenge.decided_at = timezone.now()
        challenge.save(update_fields=["status", "decided_at"])
        return Response({"detail": "Chaqiruv rad etildi."})
