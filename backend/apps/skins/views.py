from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserSkinSelection, WeaponSkin
from .serializers import UserSkinSelectionSerializer, WeaponSkinSerializer
from .services import get_loadout_for_steam_id


class SkinCatalogView(generics.ListAPIView):
    """GET /api/v1/skins/catalog/ — public (lets non-premium users preview
    what upgrading unlocks), unpaginated: always a small curated list."""

    serializer_class = WeaponSkinSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None
    queryset = WeaponSkin.objects.filter(is_active=True)


class MySkinSelectionsView(APIView):
    """GET /api/v1/skins/my-selections/ — the current premium user's picks
    across all weapons. Premium-gated the same way clan creation is (see
    apps.clans.views.ClanViewSet.perform_create)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.is_premium:
            return Response(
                {"detail": _("Skin changer faqat Premium foydalanuvchilar uchun mavjud.")},
                status=status.HTTP_403_FORBIDDEN,
            )
        selections = UserSkinSelection.objects.filter(user=request.user).select_related("skin")
        return Response(UserSkinSelectionSerializer(selections, many=True).data)


class SetSkinSelectionView(APIView):
    """PUT /api/v1/skins/my-selections/{weapon_classname}/ — body: {"skin": <id>}."""

    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, weapon_classname):
        if not request.user.is_premium:
            return Response(
                {"detail": _("Skin changer faqat Premium foydalanuvchilar uchun mavjud.")},
                status=status.HTTP_403_FORBIDDEN,
            )
        skin = get_object_or_404(WeaponSkin, id=request.data.get("skin"), is_active=True)
        selection, _created = UserSkinSelection.objects.update_or_create(
            user=request.user, weapon_classname=weapon_classname, defaults={"skin": skin},
        )
        return Response(UserSkinSelectionSerializer(selection).data)


class LoadoutView(APIView):
    """GET /api/v1/skins/loadout/{steam_id}/ — the CounterStrikeSharp
    plugin's endpoint (see server-plugins/SyvantraSkinChanger/), called
    for every connecting player on the operator's own CS2 server. Not
    JWT-authenticated (the game server isn't a browser session) — gated by
    a shared secret header instead, matching apps.payments.providers'
    "not configured -> 501, never silently fake" pattern.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request, steam_id):
        if not settings.SKIN_LOOKUP_API_KEY:
            return Response(
                {"detail": "SKIN_LOOKUP_API_KEY sozlanmagan."}, status=status.HTTP_501_NOT_IMPLEMENTED
            )
        if request.headers.get("X-Skin-Api-Key") != settings.SKIN_LOOKUP_API_KEY:
            return Response({"detail": "Invalid API key."}, status=status.HTTP_403_FORBIDDEN)

        return Response(get_loadout_for_steam_id(steam_id))
