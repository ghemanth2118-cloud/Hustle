"""Provider-agnostic LLM client contracts, error types, and health/response models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class LLMError(RuntimeError):
    """Base typed error for LLM provider and output failures."""

    def __init__(self, message: str, code: str = "LLM_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class OllamaUnavailable(LLMError):
    """Raised when the Ollama server cannot be reached or returns 5xx."""

    def __init__(self, message: str = "Ollama server is unreachable.") -> None:
        super().__init__(message, code="OLLAMA_UNAVAILABLE")


class ProviderUnavailable(LLMError):
    """Raised when a configured hosted LLM provider cannot be reached."""

    def __init__(self, message: str = "Configured AI provider is unavailable.") -> None:
        super().__init__(message, code="PROVIDER_UNAVAILABLE")


class ModelNotPulled(LLMError):
    """Raised when the configured model is missing or not pulled in Ollama."""

    def __init__(self, message: str = "Configured model is not pulled in Ollama.") -> None:
        super().__init__(message, code="MODEL_NOT_PULLED")


class GenerationTimeout(LLMError):
    """Raised when an LLM generation request exceeds its timeout."""

    def __init__(self, message: str = "LLM generation timed out.") -> None:
        super().__init__(message, code="GENERATION_TIMEOUT")


class InvalidModelOutput(LLMError):
    """Raised when the model returns empty, non-JSON, or schema-invalid output."""

    def __init__(self, message: str = "Model returned invalid output.") -> None:
        super().__init__(message, code="INVALID_MODEL_OUTPUT")


@dataclass(frozen=True)
class LLMChatRequest:
    """Normalized chat completion request."""

    system_prompt: str
    user_prompt: str
    model: str
    temperature: float
    json_schema: dict[str, Any] | str | None = None
    timeout_s: float = 45.0


@dataclass(frozen=True)
class LLMChatResponse:
    """Normalized chat completion response."""

    raw_text: str
    model: str
    provider: str
    used_fallback: bool = False
    fallback_reason: str | None = None


@dataclass(frozen=True)
class LLMHealthStatus:
    """Separate server reachability and model availability status."""

    server_reachable: bool
    model_available: bool
    model_name: str
    available_models: list[str] = field(default_factory=list)
    detail: str | None = None


class LLMProvider(Protocol):
    """Protocol implemented by local or remote LLM providers."""

    async def chat(self, request: LLMChatRequest) -> LLMChatResponse:
        """Execute a non-streaming chat completion."""

    async def health(self) -> LLMHealthStatus:
        """Report server reachability and configured model availability."""
