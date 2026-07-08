from django.utils.translation import gettext_lazy as _
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from .models import Clan, ClanMembership
from .serializers import ClanMembershipSerializer, ClanSerializer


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
        if self.action in ("join", "leave", "members"):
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
        clan = self.get_object()
        if ClanMembership.objects.filter(user=request.user).exists():
            return Response({"detail": "Siz allaqachon bir klanga a'zosiz."}, status=400)
        membership = ClanMembership.objects.create(clan=clan, user=request.user, role=ClanMembership.Role.MEMBER)
        return Response(ClanMembershipSerializer(membership).data, status=201)

    @action(detail=True, methods=["post"])
    def leave(self, request, pk=None):
        clan = self.get_object()
        deleted, _ = ClanMembership.objects.filter(clan=clan, user=request.user).delete()
        if not deleted:
            return Response({"detail": "Siz bu klan a'zosi emassiz."}, status=400)
        return Response({"detail": "Klandan chiqdingiz."}, status=200)
