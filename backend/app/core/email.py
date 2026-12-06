"""Transactional verification email adapter. Tokens are never logged."""
import httpx
from app.core.config import get_settings

class EmailDeliveryError(Exception):
    pass

def _send(email: str, name: str, url: str, subject: str, message: str) -> bool:
    settings = get_settings()
    provider = settings.email_provider.lower()
    if not provider and settings.environment == "development":
        return False  # Explicit development-only preview link is returned by the API.
    if provider != "brevo" or not settings.email_api_key:
        raise EmailDeliveryError("Email provider is not configured")
    try:
        response = httpx.post("https://api.brevo.com/v3/smtp/email", headers={"api-key": settings.email_api_key, "accept": "application/json"}, json={
            "sender": {"name": settings.email_from_name, "email": settings.email_from_address},
            "to": [{"email": email, "name": name}],
            "subject": subject,
            "textContent": f"{message}\n\n{url}\n\nIf you did not request this, ignore this message."
        }, timeout=8.0)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise EmailDeliveryError("Email delivery failed") from exc
    return True


def send_verification(email: str, name: str, url: str) -> bool:
    return _send(email, name, url, "Verify your Codezy Academy email", "Welcome to Codezy Academy. Verify your email using this link (expires in 24 hours):")

def send_password_reset(email: str, name: str, url: str) -> bool:
    return _send(email, name, url, "Reset your Codezy Academy password", "Use this link to reset your password (expires in 30 minutes):")
