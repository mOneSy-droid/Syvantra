from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import SiteBannerSerializer
from .services import get_active_banners_payload


class ActiveBannersView(APIView):
    """GET /api/v1/banners/active/ — public, cached 5 minutes (spec
    §15.4.1: called by every one of the 100k+ users, must not hit the DB
    per request)."""

    serializer_class = SiteBannerSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(get_active_banners_payload())
