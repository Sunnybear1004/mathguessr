"""환경 설정. 모든 비밀 값은 서버 환경 변수(.env)에서만 읽는다."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
except ImportError:  # python-dotenv 가 없어도 동작
    pass


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # AI (LLM) — 키는 백엔드에만 존재하며 프론트엔드로 절대 전달되지 않는다.
    llm_provider: str = os.getenv("LLM_PROVIDER", "anthropic")  # anthropic | openai
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "claude-sonnet-5-5")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "")
    llm_timeout: int = _int("LLM_TIMEOUT", 90)

    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./conjecture_lab.db")
    cors_origins: list[str] = field(
        default_factory=lambda: os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
    )

    # 계산량 제한 (서비스 보호)
    max_terms: int = _int("MAX_TERMS", 200)
    max_range: int = _int("MAX_RANGE", 20000)
    max_verify_span: int = _int("MAX_VERIFY_SPAN", 10000)
    verify_time_budget: float = float(os.getenv("VERIFY_TIME_BUDGET", "8"))
    max_expression_length: int = _int("MAX_EXPRESSION_LENGTH", 300)

    @property
    def ai_enabled(self) -> bool:
        return bool(self.llm_api_key)


settings = Settings()
