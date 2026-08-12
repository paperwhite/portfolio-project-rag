from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    llm_enabled: bool = _bool_env("LLM_ENABLED", False)
    llm_provider: str = os.getenv("LLM_PROVIDER", "mock")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    project_data_dir: Path = Path(os.getenv("PROJECT_DATA_DIR", "data/projects"))
    max_context_chars: int = _int_env("MAX_CONTEXT_CHARS", 3500)
    max_question_chars: int = _int_env("MAX_QUESTION_CHARS", 600)
    max_output_tokens: int = _int_env("MAX_OUTPUT_TOKENS", 450)
    rate_limit_per_minute: int = _int_env("RATE_LIMIT_PER_MINUTE", 12)
    rate_limit_burst: int = _int_env("RATE_LIMIT_BURST", 20)


def load_settings() -> Settings:
    return Settings()
