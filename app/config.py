"""Application configuration, model names, and runtime cost guard."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CASES_DATA_DIR = DATA_DIR / "cases"
LOCAL_STORE_DIR = DATA_DIR / "local_store"
STATIC_DIR = BASE_DIR / "app" / "static"


def _load_dotenv() -> None:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


@dataclass
class Settings:
    storage_backend: str = field(
        default_factory=lambda: os.getenv("STORAGE_BACKEND", "auto").lower()
    )
    google_cloud_project: str = field(
        default_factory=lambda: os.getenv("GOOGLE_CLOUD_PROJECT", "")
    )
    google_cloud_location: str = field(
        default_factory=lambda: os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    )
    bucket: str = field(default_factory=lambda: os.getenv("BUCKET", ""))
    gemini_api_key: str = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY", "")
    )
    use_vertexai: bool = field(
        default_factory=lambda: os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "false").lower()
        == "true"
    )
    model_fast: str = field(
        default_factory=lambda: os.getenv("MODEL_FAST", "gemini-2.5-flash")
    )
    model_smart: str = field(
        default_factory=lambda: os.getenv("MODEL_SMART", "gemini-2.5-pro")
    )
    max_llm_calls_per_case: int = field(
        default_factory=lambda: int(os.getenv("MAX_LLM_CALLS_PER_CASE", "10"))
    )
    max_daily_llm_calls: int = field(
        default_factory=lambda: int(os.getenv("MAX_DAILY_LLM_CALLS", "500"))
    )
    demo_reset_secret: str = field(
        default_factory=lambda: os.getenv("DEMO_RESET_SECRET", "zameen-guard-demo-2026")
    )

    @property
    def use_gcp_storage(self) -> bool:
        if self.storage_backend == "local":
            return False
        if self.storage_backend == "gcp":
            return bool(self.google_cloud_project)
        return bool(self.google_cloud_project and self.bucket)

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key) or (
            self.use_vertexai and bool(self.google_cloud_project)
        )


class CostGuard:
    """In-memory cost guard preventing runaway Gemini API usage per case and globally."""

    def __init__(self, max_per_case: int, max_daily: int) -> None:
        self._max_per_case = max_per_case
        self._max_daily = max_daily
        self._case_counts: dict[str, int] = {}
        self._total_calls = 0
        self._lock = Lock()

    def allow(self, case_id: str) -> bool:
        with self._lock:
            if self._total_calls >= self._max_daily:
                return False
            if self._case_counts.get(case_id, 0) >= self._max_per_case:
                return False
            self._case_counts[case_id] = self._case_counts.get(case_id, 0) + 1
            self._total_calls += 1
            return True

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {
                "total_calls": self._total_calls,
                "max_daily": self._max_daily,
                "max_per_case": self._max_per_case,
            }


settings = Settings()
cost_guard = CostGuard(settings.max_llm_calls_per_case, settings.max_daily_llm_calls)
