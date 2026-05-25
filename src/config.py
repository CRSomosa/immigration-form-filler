"""Centralized configuration."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    clio_mode: str = "mock"            # "mock" | "api"
    clio_api_base: str = "https://app.clio.com/api/v4"
    clio_access_token: str = ""

    confidence_threshold: float = 0.75

    app_title: str = "Immigration Form Filler"
    firm_name: str = "Ramos Immigration Law PLLC"


settings = Settings()
