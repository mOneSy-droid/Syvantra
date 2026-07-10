from .models import Transaction


def mark_transaction_succeeded(transaction: Transaction) -> Transaction:
    """The single place a confirmed payment (a real provider webhook, once
    credentials exist — see apps.payments.views.ProviderWebhookView) marks
    a Transaction paid and triggers whatever that purpose unlocks.
    Idempotent, so a retried webhook delivery is harmless.
    """
    if transaction.status == Transaction.Status.SUCCEEDED:
        return transaction

    transaction.status = Transaction.Status.SUCCEEDED
    transaction.save(update_fields=["status"])

    if transaction.purpose == "battle_pass":
        from apps.seasons.services import grant_premium_pass

        grant_premium_pass(transaction.user)
    elif transaction.purpose == "premium":
        transaction.user.is_premium = True
        transaction.user.save(update_fields=["is_premium"])

    return transaction
