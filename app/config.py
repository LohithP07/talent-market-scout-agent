from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. All values can be supplied via environment or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # LLM
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_fallback_model: str = "gpt-4o-mini"
    llm_base_url: str | None = None
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    google_api_key: str | None = None
    nvidia_api_key: str | None = None

    # Jobs data
    adzuna_app_id: str | None = None
    adzuna_app_key: str | None = None

    # Search policy
    max_relevant_target: int = 50
    max_search_attempts: int = 2
    max_postings: int = 300
    batch_size: int = 30
    max_tool_calls: int = 6
    results_per_page: int = 50
    default_max_days_old: int = 30

    # Transport / cache
    request_timeout_seconds: int = 15
    adzuna_max_retries: int = 3
    cache_ttl_hours: int = 6
    adzuna_cache_dir: str = ".cache/adzuna"

    # Meta
    prompt_version: str = "2026-12-12.1"
    data_source: str = "Adzuna API"

    @property
    def llm_key(self) -> str | None:
        provider = self.llm_provider.lower()
        if provider in {"google", "gemini", "google_genai"}:
            return self.google_api_key
        if provider == "anthropic":
            return self.anthropic_api_key
        if provider in {"nvidia", "nemotron"}:
            return self.nvidia_api_key
        return self.openai_api_key

    def has_llm(self) -> bool:
        return bool(self.llm_key)

    def has_adzuna(self) -> bool:
        return bool(self.adzuna_app_id and self.adzuna_app_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
