"""
Payme/Click integration (spec §Bosqich 10/14) — deliberately sandboxed.
No real merchant credentials exist in this environment, so every provider
method fails loudly with ProviderNotConfigured rather than pretending to
succeed. This is the exact seam a real integration plugs into later: swap
the `if not configured: raise` guard for a real HTTP call, nothing else
about the call sites (views, Transaction model) needs to change.
"""
import abc
import hashlib
import hmac

from django.conf import settings


class ProviderNotConfigured(Exception):
    pass


class PaymentProvider(abc.ABC):
    @abc.abstractmethod
    def create_invoice(self, *, amount, order_id: str) -> dict:
        ...

    @abc.abstractmethod
    def verify_webhook_signature(self, *, payload: bytes, signature: str) -> bool:
        ...


class PaymeProvider(PaymentProvider):
    def __init__(self):
        self.merchant_id = settings.PAYME_MERCHANT_ID
        self.secret_key = settings.PAYME_SECRET_KEY

    def _require_configured(self):
        if not self.merchant_id or not self.secret_key:
            raise ProviderNotConfigured(
                "PAYME_MERCHANT_ID / PAYME_SECRET_KEY sozlanmagan — Payme biznes "
                "akkaunt kredensiallari kelgach avtomatik faollashadi."
            )

    def create_invoice(self, *, amount, order_id: str) -> dict:
        self._require_configured()
        raise NotImplementedError("Payme Merchant API call — needs real credentials to implement/test against.")

    def verify_webhook_signature(self, *, payload: bytes, signature: str) -> bool:
        self._require_configured()
        expected = hmac.new(self.secret_key.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)


class ClickProvider(PaymentProvider):
    def __init__(self):
        self.merchant_id = settings.CLICK_MERCHANT_ID
        self.secret_key = settings.CLICK_SECRET_KEY

    def _require_configured(self):
        if not self.merchant_id or not self.secret_key:
            raise ProviderNotConfigured(
                "CLICK_MERCHANT_ID / CLICK_SECRET_KEY sozlanmagan — Click biznes "
                "akkaunt kredensiallari kelgach avtomatik faollashadi."
            )

    def create_invoice(self, *, amount, order_id: str) -> dict:
        self._require_configured()
        raise NotImplementedError("Click Merchant API call — needs real credentials to implement/test against.")

    def verify_webhook_signature(self, *, payload: bytes, signature: str) -> bool:
        self._require_configured()
        expected = hmac.new(self.secret_key.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)


def get_provider(name: str) -> PaymentProvider:
    return {"payme": PaymeProvider, "click": ClickProvider}[name]()
