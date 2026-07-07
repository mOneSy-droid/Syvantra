from django.urls import reverse
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Transaction


class InvoiceIdempotencyTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="pay@test.com", nickname="Payer", password="StrongPass123")
        from rest_framework_simplejwt.tokens import RefreshToken

        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unconfigured_provider_returns_501_not_fake_success(self):
        response = self.client.post(
            reverse("payments-invoice"),
            {"provider": "payme", "amount": "50000.00", "idempotency_key": "order-1"},
            format="json",
        )
        self.assertEqual(response.status_code, 501)
        self.assertEqual(Transaction.objects.count(), 1)

    def test_duplicate_idempotency_key_does_not_create_second_transaction(self):
        payload = {"provider": "payme", "amount": "50000.00", "idempotency_key": "order-2"}
        self.client.post(reverse("payments-invoice"), payload, format="json")
        self.client.post(reverse("payments-invoice"), payload, format="json")
        self.assertEqual(Transaction.objects.filter(idempotency_key="order-2").count(), 1)

    def test_webhook_unconfigured_returns_501(self):
        response = self.client.post(
            reverse("payments-webhook", kwargs={"provider": "click"}),
            data=b"{}",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 501)
