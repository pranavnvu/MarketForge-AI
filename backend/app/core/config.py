"""Application configuration powered by Pydantic Settings."""

from functools import lru_cache
from typing import List, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables and backend/.env."""

    # Application
    APP_NAME: str = "MarketForge AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    # Database (SQLite initially)
    DATABASE_URL: str = "sqlite:///./marketforge.db"

    # JWT Authentication
    JWT_SECRET_KEY: str = "dev-only-change-me-in-production-marketforge-ai-secret-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    RESET_TOKEN_EXPIRE_MINUTES: int = 30

    # LLM Provider Management (Primary + Alternate Fallback Providers)
    LLM_PROVIDER: Literal["openai", "gemini", "ollama"] = "openai"
    LLM_FALLBACK_PROVIDERS: List[str] = ["openai", "gemini"]

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini/gemini-2.0-flash"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "ollama/llama3.1"

    # Token Allowance & Stripe Usage Billing
    FREE_INPUT_TOKENS: int = 200_000
    FREE_OUTPUT_TOKENS: int = 200_000
    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    # CrewAI Multi-Agent Workflow Controls
    MAX_REVISION_ATTEMPTS: int = 3
    SEO_APPROVAL_THRESHOLD: int = 75
    CREW_VERBOSE: bool = False

    # Email Delivery (Resend or SMTP)
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "MarketForge AI <onboarding@resend.dev>"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True

    # Rate Limiting (requests per minute per client IP on auth/generation routes)
    RATE_LIMIT_PER_MINUTE: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", "LLM_FALLBACK_PROVIDERS", mode="before")
    @classmethod
    def parse_string_list(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                import json

                return json.loads(stripped)
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value

    @field_validator("MAX_REVISION_ATTEMPTS")
    @classmethod
    def clamp_revision_attempts(cls, value: int) -> int:
        if value < 0 or value > 5:
            raise ValueError("MAX_REVISION_ATTEMPTS must be between 0 and 5")
        return value

    @field_validator("SEO_APPROVAL_THRESHOLD")
    @classmethod
    def clamp_threshold(cls, value: int) -> int:
        if value < 1 or value > 100:
            raise ValueError("SEO_APPROVAL_THRESHOLD must be between 1 and 100")
        return value

    def model_for_provider(self, provider: str) -> str:
        p = provider.lower().strip()
        if p == "gemini":
            return self.GEMINI_MODEL
        if p == "ollama":
            return self.OLLAMA_MODEL
        return self.OPENAI_MODEL

    def is_provider_configured(self, provider: str) -> bool:
        p = provider.lower().strip()
        if p == "openai":
            return bool(self.OPENAI_API_KEY and not self.OPENAI_API_KEY.startswith("sk-your-"))
        if p == "gemini":
            return bool(self.GEMINI_API_KEY and not self.GEMINI_API_KEY.startswith("your-"))
        if p == "ollama":
            return bool(self.OLLAMA_BASE_URL)
        return False

    @property
    def active_model(self) -> str:
        """Return the configured model identifier for the primary LLM provider."""
        return self.model_for_provider(self.LLM_PROVIDER)

    @property
    def is_llm_configured(self) -> bool:
        """Check whether the primary or any alternate fallback provider is configured."""
        if self.is_provider_configured(self.LLM_PROVIDER):
            return True
        return any(self.is_provider_configured(p) for p in self.LLM_FALLBACK_PROVIDERS)

    @property
    def is_stripe_configured(self) -> bool:
        return bool(
            self.STRIPE_SECRET_KEY
            and self.STRIPE_SECRET_KEY.startswith(("sk_test_", "sk_live_"))
            and "your-" not in self.STRIPE_SECRET_KEY
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()


settings = get_settings()
