"""
Centralized application settings.

All values are loaded from environment variables (see .env.example).
Using pydantic-settings gives us validation + type coercion + a single
source of truth instead of scattered os.environ.get() calls.
"""
from functools import lru_cache
from typing import Union, Annotated

from pydantic import model_validator, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ---- Supabase ----
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_jwt_secret: str

    # ---- App ----
    environment: str = "development"
    frontend_url: str = "http://localhost:5173"
    cors_origins: Union[list[str], str] = ["http://localhost:5173"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, list[str]]) -> list[str]:
        def _normalize(items: list) -> list[str]:
            normalized = []
            for item in items:
                s = str(item).strip()
                if not s:
                    continue
                normalized.append(s if s == "*" else s.rstrip("/"))
            return normalized

        if isinstance(v, str):
            v_clean = v.strip()
            if not v_clean:
                return ["http://localhost:5173"]
            if v_clean.startswith("[") and v_clean.endswith("]"):
                import json
                try:
                    parsed = json.loads(v_clean)
                    if isinstance(parsed, list):
                        return _normalize(parsed)
                except json.JSONDecodeError:
                    pass
            return _normalize(v_clean.split(","))
        if isinstance(v, list):
            return _normalize(v)
        return v

    @model_validator(mode="after")
    def validate_production_cors(self) -> "Settings":
        if self.environment == "production":
            is_invalid = (
                not self.cors_origins or
                any("localhost" in origin or "127.0.0.1" in origin for origin in self.cors_origins)
            )
            if is_invalid:
                raise ValueError(
                    "CORS_ORIGINS must be explicitly set to real origins in production.")
        return self

    # ---- Auth / JWT ----
    access_token_audience: str = "authenticated"

    # ---- Account lockout policy ----
    login_max_attempts: int = 5
    login_lockout_minutes: int = 15

    # ---- Rate limiting ----
    rate_limit_login: str = "10/minute"
    rate_limit_password_reset: str = "5/minute"

    # ---- AI Assistant / LLM ----
    anthropic_api_key: Union[str, None] = None
    claude_advisory_model: str = "claude-sonnet-5"
    gemini_api_key: Union[str, None] = None
    google_api_key: Union[str, None] = None
    ai_model_name: str = "gemini-2.5-flash"


@lru_cache
def get_settings() -> Settings:
    kwargs: dict = {}
    return Settings(**kwargs)
