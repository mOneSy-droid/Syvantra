from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User

from .models import Friendship, Party, PartyChatMessage, PartyMembership
from .serializers import (
    FriendshipSerializer,
    PartyChatMessageSerializer,
    PartySerializer,
)
from .services import (
    SocialError,
    create_party,
    invite_to_party,
    kick_from_party,
    leave_party,
    respond_to_friend_request,
    send_friend_request,
)


class FriendListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        friendships = Friendship.objects.filter(
            Q(from_user=request.user) | Q(to_user=request.user),
            status=Friendship.Status.ACCEPTED,
        ).select_related("from_user", "to_user")
        return Response(FriendshipSerializer(friendships, many=True).data)


class FriendRequestListView(APIView):
    """Pending incoming requests — the ones the current user needs to act on."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        pending = Friendship.objects.filter(
            to_user=request.user, status=Friendship.Status.PENDING
        ).select_related("from_user", "to_user")
        return Response(FriendshipSerializer(pending, many=True).data)

    def post(self, request):
        nickname = request.data.get("nickname")
        to_user = get_object_or_404(User, nickname__iexact=nickname)
        try:
            friendship = send_friend_request(request.user, to_user)
        except SocialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(FriendshipSerializer(friendship).data, status=status.HTTP_201_CREATED)


class FriendRequestRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, friendship_id):
        friendship = get_object_or_404(Friendship, id=friendship_id)
        accept = bool(request.data.get("accept"))
        try:
            friendship = respond_to_friend_request(friendship, request.user, accept)
        except SocialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(FriendshipSerializer(friendship).data)


class FriendRemoveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, friendship_id):
        friendship = get_object_or_404(
            Friendship, Q(from_user=request.user) | Q(to_user=request.user), id=friendship_id
        )
        friendship.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PartyViewSet(viewsets.GenericViewSet):
    queryset = Party.objects.select_related("leader").prefetch_related("memberships__user")
    serializer_class = PartySerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request):
        try:
            party = create_party(request.user)
        except SocialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(party).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="my")
    def my_party(self, request):
        membership = PartyMembership.objects.filter(user=request.user).select_related("party").first()
        if not membership:
            return Response({"detail": "Siz hech qanday partiyada emassiz."}, status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(membership.party).data)

    @action(detail=True, methods=["post"])
    def invite(self, request, pk=None):
        party = self.get_object()
        nickname = request.data.get("nickname")
        invitee = get_object_or_404(User, nickname__iexact=nickname)
        try:
            invite_to_party(party, request.user, invitee)
        except SocialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        party.refresh_from_db()  # prefetch_related cached memberships as of get_object()
        self._broadcast_party_update(party, f"{invitee.nickname} partiyaga qo'shildi.")
        return Response(self.get_serializer(party).data)

    @action(detail=True, methods=["post"])
    def leave(self, request, pk=None):
        party = self.get_object()
        try:
            leave_party(party, request.user)
        except SocialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        self._broadcast_party_update(party, f"{request.user.nickname} partiyadan chiqdi.")
        return Response({"detail": "Partiyadan chiqdingiz."})

    @action(detail=True, methods=["post"])
    def kick(self, request, pk=None):
        party = self.get_object()
        target = get_object_or_404(User, id=request.data.get("user_id"))
        try:
            kick_from_party(party, request.user, target)
        except SocialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        party.refresh_from_db()
        self._broadcast_party_update(party, f"{target.nickname} partiyadan chiqarildi.")
        return Response(self.get_serializer(party).data)

    def _broadcast_party_update(self, party, message: str) -> None:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"party_{party.id}",
            {"type": "party.update", "message": message, "members": self.get_serializer(party).data["members"]},
        )

    @action(detail=True, methods=["get"])
    def messages(self, request, pk=None):
        party = self.get_object()
        if not PartyMembership.objects.filter(party=party, user=request.user).exists():
            return Response({"detail": "Siz bu partiya a'zosi emassiz."}, status=status.HTTP_403_FORBIDDEN)
        recent = party.chat_messages.select_related("sender").order_by("-created_at")[:50]
        return Response(PartyChatMessageSerializer(reversed(list(recent)), many=True).data)
