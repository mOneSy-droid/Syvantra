from rest_framework import generics, permissions

from .models import Report
from .serializers import ReportSerializer


class ReportCreateView(generics.CreateAPIView):
    """POST /api/v1/reports/ — anti-cheat layer one: any authenticated
    player can flag another. See apps.trust.signals for the automatic
    trust-score weight + 24h escalation this triggers."""

    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_context(self):
        return {"request": self.request}


class MyReportsView(generics.ListAPIView):
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Report.objects.filter(reporter=self.request.user)

    def get_serializer_context(self):
        return {"request": self.request}
