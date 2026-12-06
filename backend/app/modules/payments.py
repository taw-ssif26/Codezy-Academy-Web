"""Payment provider abstraction.

Enrollment logic never depends on a specific provider. The default
TestProvider is clearly labelled: it simulates the full flow (intent →
webhook → verification → idempotency → grant) so the system can be tested
end-to-end without real credentials. Live providers (Stripe, bKash, etc.)
implement the same interface; until configured, payments run in test mode
and NO real charges are made.
"""

import hashlib
import hmac
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass
class PaymentIntent:
    provider: str
    intent_id: str
    amount_cents: int
    currency: str = "BDT"
    test_mode: bool = True


@dataclass
class WebhookResult:
    intent_id: str
    status: str  # "succeeded" | "failed"
    signature_valid: bool


class PaymentProvider(ABC):
    name: str = "base"

    @abstractmethod
    def create_intent(self, amount_cents: int, idempotency_key: str) -> PaymentIntent:
        ...

    @abstractmethod
    def verify_webhook(self, raw_body: bytes, signature: str) -> WebhookResult:
        ...


class TestProvider(PaymentProvider):
    """Simulated provider for development and tests. Clearly labelled test mode."""

    name = "test"

    def create_intent(self, amount_cents: int, idempotency_key: str) -> PaymentIntent:
        # Deterministic intent id from the idempotency key (safe retries).
        digest = hashlib.sha256(idempotency_key.encode()).hexdigest()[:16]
        return PaymentIntent(
            provider=self.name,
            intent_id=f"test_pi_{digest}",
            amount_cents=amount_cents,
            test_mode=True,
        )

    def verify_webhook(self, raw_body: bytes, signature: str) -> WebhookResult:
        settings = get_settings()
        secret = settings.payment_webhook_secret or "test-webhook-secret"
        expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
        valid = hmac.compare_digest(expected, signature)
        # Test webhooks carry the intent id as the first line of the body.
        intent_id = raw_body.decode("utf-8", errors="ignore").splitlines()[0].strip() if raw_body else ""
        return WebhookResult(intent_id=intent_id, status="succeeded", signature_valid=valid)


def get_payment_provider() -> PaymentProvider:
    """Return the configured provider, or the labelled test provider."""
    settings = get_settings()
    if settings.payment_provider and not settings.payment_test_mode:
        # Live provider wiring lands here when credentials are supplied.
        # Until then we never pretend live payments work.
        raise RuntimeError(
            f"Payment provider '{settings.payment_provider}' is configured but not "
            "implemented yet. Set PAYMENT_TEST_MODE=true to use the test provider."
        )
    return TestProvider()


def sign_test_webhook(body: bytes) -> str:
    """Helper for tests/dev: sign a test webhook body."""
    settings = get_settings()
    secret = settings.payment_webhook_secret or "test-webhook-secret"
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
