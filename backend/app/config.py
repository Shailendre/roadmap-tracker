"""T007: application settings, read from the environment (`.env` in development).

Secrets are `SecretStr`, so they never appear in reprs or logs (constitution IV).
"""

from functools import lru_cache
from typing import Literal, Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@127.0.0.1:54322/postgres"
    supabase_url: str = "http://127.0.0.1:54321"
    # Single-user allow-list (D1)
    allowed_email: str

    # AI (D7, D8, R2)
    llm_adapter: Literal["claude", "null", "fixture"] = "null"
    run_worker: bool = True  # the in-process job worker (R4); off for one-off commands
    llm_fixtures_dir: str = "tests/llm_fixtures"  # recorded outputs for LLM_ADAPTER=fixture
    anthropic_api_key: SecretStr | None = None
    model_reasoning: str = "claude-sonnet-5-6"
    model_fast: str = "claude-haiku-5-5"
    ai_cap_usd_default: float = 10
    ai_confirm_above_usd: float = 1

    # Telegram (unit 001)
    tg_bot_token: SecretStr | None = None
    tg_webhook_secret: SecretStr | None = None

    @field_validator("allowed_email")
    @classmethod
    def _normalise_email(cls, v: str) -> str:
        return v.strip().lower()

    @model_validator(mode="after")
    def _claude_needs_key(self) -> Self:
        if self.llm_adapter == "claude" and not self.anthropic_api_key:
            raise ValueError("LLM_ADAPTER=claude requires ANTHROPIC_API_KEY")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
