from unittest.mock import patch

from django.urls import reverse
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Transaction
from .services import mark_transaction_succeeded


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

    def test_verified_webhook_with_known_transaction_marks_succeeded(self):
        transaction = Transaction.objects.create(
            user=self.user, provider=Transaction.Provider.CLICK, amount="10000.00",
            idempotency_key="order-verified", purpose="premium",
        )
        with patch("apps.payments.providers.ClickProvider.verify_webhook_signature", return_value=True):
            response = self.client.post(
                reverse("payments-webhook", kwargs={"provider": "click"}),
                data={"transaction_id": transaction.id},
                format="json",
            )
        self.assertEqual(response.status_code, 200)
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, Transaction.Status.SUCCEEDED)


class MarkTransactionSucceededTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="pay2@test.com", nickname="Payer2", password="StrongPass123")

    def test_idempotent_when_already_succeeded(self):
        transaction = Transaction.objects.create(
            user=self.user, provider=Transaction.Provider.PAYME, amount="1.00",
            idempotency_key="idem-1", status=Transaction.Status.SUCCEEDED,
        )
        result = mark_transaction_succeeded(transaction)
        self.assertEqual(result.status, Transaction.Status.SUCCEEDED)

    def test_battle_pass_purpose_grants_premium_pass(self):
        from datetime import date

        from apps.seasons.models import Season, UserSeasonProgress

        Season.objects.create(name="Season 1", start_date=date.today(), end_date=date.today(), is_active=True)
        transaction = Transaction.objects.create(
            user=self.user, provider=Transaction.Provider.PAYME, amount="1.00",
            idempotency_key="idem-2", purpose="battle_pass",
        )
        mark_transaction_succeeded(transaction)
        self.assertTrue(UserSeasonProgress.objects.get(user=self.user).has_premium_pass)
