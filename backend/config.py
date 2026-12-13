"""Application settings and algorithm constants for Hustle backend."""

import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("hustle.config")

# Algorithm constants (docs/06-algorithms.md, Section 1)
DEFAULT_MASTERY: float = 0.5
GREEN_MIN: float = 0.7
RED_MAX: float = 0.4
WEAK_THRESHOLD: float = 0.5
K: float = 0.3
LOGISTIC_SCALE: int = 4
GUESS_FLOOR: float = 0.25
DIFFICULTY_TARGET: dict[int, float] = {1: 0.3, 2: 0.5, 3: 0.7}
QUIZ_LENGTH: int = 10
MAX_PROBES: int = 4
MAX_CONSECUTIVE_ON_CONCEPT: int = 3

# Concept and PDF validation bounds (docs/04-database-schema.md, 05-api-contract.md, 07-llm-prompt-spec.md)
MIN_CONCEPT_WEIGHT: int = 1
MAX_CONCEPT_WEIGHT: int = 3
PDF_MAX_BYTES: int = 20 * 1024 * 1024
PDF_MIN_TEXT_CHARS: int = 500

# Revision scheduler constants (docs/06-algorithms.md, Section 7)
REVIEW_INTERVAL_RED_DAYS: int = 1
REVIEW_INTERVAL_YELLOW_DAYS: int = 3
REVIEW_INTERVAL_GREEN_BASE_DAYS: int = 7
REVIEW_INTERVAL_MAX_DAYS: int = 30
ESTIMATED_MINUTES_BY_STATUS: dict[str, int] = {
    "red": 20,
    "yellow": 10,
    "green": 5,
}

# Demo student defaults (docs/04-database-schema.md, Section 1)
DEMO_STUDENT_ID: int = 1
DEMO_STUDENT_NAME: str = "Demo Student"

# RAG pipeline constants
RAG_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
RAG_COLLECTION_NAME: str = "hustle_documents"
RAG_CHUNK_SIZE_TOKENS: int = 400
RAG_CHUNK_OVERLAP_TOKENS: int = 50
RAG_TOP_K: int = 5
MIN_RELEVANCE_SCORE: float = 0.25

_ENV_VAR_NAMES: tuple[str, ...] = (
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL",
    "DATABASE_URL",
    "FRONTEND_ORIGIN",
)


class Settings(BaseSettings):
    """Environment configuration loaded safely with non-crashing defaults."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = ""
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = ""
    DATABASE_URL: str = "sqlite:///./hustle.db"
    FRONTEND_ORIGIN: str = "http://localhost:5173,https://hustle-gamma.vercel.app"
    RAG_EMBEDDING_MODEL: str = RAG_EMBEDDING_MODEL
    RAG_CHROMA_DIR: str = "./chroma_db"
    RAG_COLLECTION_NAME: str = RAG_COLLECTION_NAME
    MIN_RELEVANCE_SCORE: float = MIN_RELEVANCE_SCORE
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = ""
    OLLAMA_FIRST_CALL_TIMEOUT_S: float = 120.0
    OLLAMA_TIMEOUT_S: float = 45.0
    OLLAMA_TEMPERATURE: float = 0.1
    OLLAMA_MAX_RETRIES: int = 2
    AI_ALLOW_FALLBACK: bool = False
    AI_FALLBACK_PROVIDER: str = ""


def warn_missing_env_vars(settings: Settings) -> None:
    """Log warnings for unset environment variables using names only."""
    for var_name in _ENV_VAR_NAMES:
        value = getattr(settings, var_name, "")
        if not str(value).strip():
            logger.warning("Environment variable %s is not set.", var_name)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache application settings without crashing on missing values."""
    loaded = Settings()
    warn_missing_env_vars(loaded)
    return loaded


settings = get_settings()
