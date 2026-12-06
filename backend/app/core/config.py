"""Application settings with startup validation.

Required production settings are validated at startup — the app refuses to
boot with insecure defaults in production. See .env.example for all variables.
"""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = Field(default="development")
    database_url: str = Field(default="sqlite:///./codezy_dev.db")
    redis_url: str = Field(default="")
    secret_key: str = Field(default="dev-only-insecure-key-change-me")
    cors_origins: str = Field(default="http://localhost:3000")
    auth_rate_limit_enabled: bool = Field(default=True)
    waitlist_worker_enabled: bool = Field(default=True)
    admin_mail_worker_enabled: bool = Field(default=True)
    turnstile_enabled: bool = Field(default=False)
    turnstile_site_key: str = Field(default="")
    turnstile_secret_key: str = Field(default="", repr=False)
    turnstile_allowed_hostnames: str = Field(default="")
    frontend_url: str = Field(default="http://localhost:3000")

    # Object storage (blank = local dev adapter, never for production)
    storage_backend: str = Field(default="")
    storage_bucket: str = Field(default="")
    storage_region: str = Field(default="")
    storage_access_key: str = Field(default="")
    storage_secret_key: str = Field(default="")
    storage_endpoint_url: str = Field(default="")

    # Email (blank = test mode: logged, never sent)
    email_provider: str = Field(default="")
    email_api_key: str = Field(default="")
    email_from_address: str = Field(default="noreply@example.com")
    email_from_name: str = Field(default="Codezy Academy")

    # Payments (blank provider = clearly labelled test mode)
    mfa_encryption_key: str = Field(default="")
    payment_credential_key: str = Field(default="")
    payment_provider: str = Field(default="")
    payment_api_key: str = Field(default="")
    payment_webhook_secret: str = Field(default="")
    payment_test_mode: bool = Field(default=True)

    @field_validator("environment")
    @classmethod
    def _valid_env(cls, v: str) -> str:
        v = v.lower()
        if v not in {"development", "staging", "production"}:
            raise ValueError("ENVIRONMENT must be development, staging, or production")
        return v

    @field_validator("database_url")
    @classmethod
    def _db_url_present(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("DATABASE_URL must not be empty")
        return v

    def validate_for_startup(self) -> None:
        """Fail fast on insecure production configuration."""
        if self.turnstile_enabled and not (self.turnstile_site_key and self.turnstile_secret_key and self.turnstile_allowed_hostnames.strip()):
            raise RuntimeError("Turnstile needs site key, secret key and allowed hostnames")
        if self.environment == "production":
            from cryptography.fernet import Fernet
            try: Fernet(self.mfa_encryption_key.encode())
            except (ValueError, TypeError): raise RuntimeError("MFA_ENCRYPTION_KEY must be configured in production")
            if not self.auth_rate_limit_enabled:
                raise RuntimeError("Authentication rate limiting is required in production")
            if not self.turnstile_enabled:
                raise RuntimeError("Production requires Cloudflare Turnstile configuration")
            if self.secret_key in {"dev-only-insecure-key-change-me", "change-me-in-production-use-a-long-random-value"} or len(self.secret_key) < 32:
                raise RuntimeError(
                    "SECRET_KEY must be a long random value in production "
                    "(generate: python -c \"import secrets; print(secrets.token_urlsafe(64))\")"
                )
            if self.database_url.startswith("sqlite"):
                raise RuntimeError("Production requires PostgreSQL, not SQLite")
            if self.email_provider.lower() != "brevo" or not self.email_api_key or self.email_from_address.endswith("@example.com"):
                raise RuntimeError("Production requires a configured Brevo sender and API key")
            if not self.frontend_url.startswith("https://"):
                raise RuntimeError("Production FRONTEND_URL must use HTTPS")
            if not self.storage_backend:
                raise RuntimeError("STORAGE_BACKEND must be configured in production")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def payments_live(self) -> bool:
        return bool(self.payment_provider) and not self.payment_test_mode


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_for_startup()
    return settings
