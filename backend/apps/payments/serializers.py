from decimal import Decimal

from rest_framework import serializers

from .models import Transaction


class CreateInvoiceSerializer(serializers.Serializer):
    provider = serializers.ChoiceField(choices=Transaction.Provider.choices)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    purpose = serializers.CharField(max_length=64, required=False, allow_blank=True)
    idempotency_key = serializers.CharField(max_length=128)


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ["id", "provider", "amount", "status", "purpose", "external_id", "created_at"]
        read_only_fields = fields
