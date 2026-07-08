from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Transaction
from .providers import ProviderNotConfigured, get_provider
from .serializers import CreateInvoiceSerializer, TransactionSerializer
from .services import mark_transaction_succeeded


class CreateInvoiceView(generics.GenericAPIView):
    """POST /api/v1/payments/invoice/ — idempotent by `idempotency_key`:
    replays of the same key return the original Transaction instead of
    creating a duplicate charge (spec §11.2)."""

    serializer_class = CreateInvoiceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        transaction, created = Transaction.objects.get_or_create(
            idempotency_key=data["idempotency_key"],
            defaults={
                "user": request.user,
                "provider": data["provider"],
                "amount": data["amount"],
                "purpose": data.get("purpose", ""),
            },
        )
        if not created:
            return Response(TransactionSerializer(transaction).data, status=200)

        provider = get_provider(data["provider"])
        try:
            invoice = provider.create_invoice(amount=data["amount"], order_id=str(transaction.id))
        except (ProviderNotConfigured, NotImplementedError) as exc:
            return Response(
                {
                    "detail": str(exc),
                    "transaction": TransactionSerializer(transaction).data,
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        return Response({"invoice": invoice, "transaction": TransactionSerializer(transaction).data}, status=201)


class MyTransactionsView(generics.ListAPIView):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)


@method_decorator(csrf_exempt, name="dispatch")
class ProviderWebhookView(APIView):
    """POST /api/v1/payments/webhook/<provider>/ — signature-verified when
    the provider is configured; returns 501 (clearly a stub, never a
    silent fake-success) otherwise."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(exclude=True)  # webhook, not an interactive/browsable endpoint
    def post(self, request, provider):
        try:
            svc = get_provider(provider)
        except KeyError:
            return Response({"detail": "Unknown provider"}, status=404)

        signature = request.headers.get("X-Signature", "")
        try:
            valid = svc.verify_webhook_signature(payload=request.body, signature=signature)
        except ProviderNotConfigured as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_501_NOT_IMPLEMENTED)

        if not valid:
            return Response({"detail": "Invalid signature"}, status=400)

        # Real Payme/Click payload parsing (order/transaction id field names,
        # amount reconciliation, etc.) isn't implemented — no real merchant
        # credentials exist to test against (see providers.py). The one
        # piece that IS real: once a transaction is identified, marking it
        # paid goes through the same mark_transaction_succeeded used
        # everywhere else, so purpose-specific side effects (e.g.
        # purpose="battle_pass" -> apps.seasons.services.grant_premium_pass)
        # are wired correctly for whenever real payload parsing lands.
        transaction_id = request.data.get("transaction_id") if hasattr(request, "data") else None
        transaction = Transaction.objects.filter(pk=transaction_id).first() if transaction_id else None
        if transaction is None:
            return Response({"detail": "Webhook processing not yet implemented"}, status=status.HTTP_501_NOT_IMPLEMENTED)

        mark_transaction_succeeded(transaction)
        return Response({"detail": "ok"})
