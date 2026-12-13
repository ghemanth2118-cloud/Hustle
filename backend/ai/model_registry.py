"""Model configuration registry and Ollama /api/tags metadata parser."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

try:
    from backend.config import settings
except ImportError:
    from config import settings


@dataclass(frozen=True)
class ModelInfo:
    """Metadata for a locally available or configured LLM."""

    name: str
    provider: str
    size_bytes: int | None = None
    family: str | None = None
    parameter_size: str | None = None
    quantization_level: str | None = None


class ModelRegistry:
    """Tracks configured primary/fallback models without hardcoding model names."""

    def __init__(
        self,
        *,
        primary_model: str | None = None,
        allow_fallback: bool | None = None,
        fallback_provider: str | None = None,
        fallback_model: str | None = None,
    ) -> None:
        self.primary_model: str = (
            settings.OLLAMA_MODEL if primary_model is None else primary_model
        ).strip()
        self.allow_fallback: bool = (
            settings.AI_ALLOW_FALLBACK if allow_fallback is None else bool(allow_fallback)
        )
        self.fallback_provider: str = (
            settings.AI_FALLBACK_PROVIDER if fallback_provider is None else fallback_provider
        ).strip()
        self.fallback_model: str = (
            settings.OPENROUTER_MODEL if fallback_model is None else fallback_model
        ).strip()

    def is_model_available(
        self,
        available_names: Iterable[str],
        model_name: str | None = None,
    ) -> bool:
        """Return True only when target model is configured and present in available_names."""
        target = (self.primary_model if model_name is None else model_name).strip()
        if not target:
            return False

        names = {name.strip() for name in available_names if name and name.strip()}
        if target in names:
            return True
        if ":" not in target and f"{target}:latest" in names:
            return True
        return False

    def get_fallback_spec(self) -> tuple[str, str] | None:
        """Return (provider, model_name) only when fallback is explicitly enabled."""
        if not self.allow_fallback or not self.fallback_provider or not self.fallback_model:
            return None
        return self.fallback_provider, self.fallback_model

    @staticmethod
    def parse_ollama_tags(payload: dict[str, Any]) -> list[ModelInfo]:
        """Parse Ollama GET /api/tags JSON response into ModelInfo records."""
        models: list[ModelInfo] = []
        for entry in payload.get("models") or []:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or entry.get("model") or "").strip()
            if not name:
                continue
            details = entry.get("details") if isinstance(entry.get("details"), dict) else {}
            raw_size = entry.get("size")
            models.append(
                ModelInfo(
                    name=name,
                    provider="ollama",
                    size_bytes=int(raw_size) if isinstance(raw_size, int) else None,
                    family=str(details["family"]) if details.get("family") else None,
                    parameter_size=(
                        str(details["parameter_size"])
                        if details.get("parameter_size")
                        else None
                    ),
                    quantization_level=(
                        str(details["quantization_level"])
                        if details.get("quantization_level")
                        else None
                    ),
                )
            )
        return models
