"""Build the configured generation provider chain without exposing API keys."""

from __future__ import annotations

try:
    from backend.ai.llm_client import LLMError, LLMProvider
    from backend.ai.hosted_provider import FallbackProvider, GeminiProvider, OpenRouterProvider
    from backend.ai.ollama_provider import OllamaProvider
    from backend.config import settings
except ImportError:
    from ai.llm_client import LLMError, LLMProvider
    from ai.hosted_provider import FallbackProvider, GeminiProvider, OpenRouterProvider
    from ai.ollama_provider import OllamaProvider
    from config import settings


def configured_model_name() -> str:
    """Return the model for the first fully configured provider."""
    if settings.GEMINI_API_KEY.strip() and settings.GEMINI_MODEL.strip():
        return settings.GEMINI_MODEL.strip()
    if settings.OPENROUTER_API_KEY.strip() and settings.OPENROUTER_MODEL.strip():
        return settings.OPENROUTER_MODEL.strip()
    return settings.OLLAMA_MODEL.strip()


def create_generation_provider() -> LLMProvider:
    """Prefer Gemini, then OpenRouter, then configured Ollama."""
    for provider_name, api_key, model_name in (
        ("Gemini", settings.GEMINI_API_KEY, settings.GEMINI_MODEL),
        ("OpenRouter", settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL),
    ):
        if bool(api_key.strip()) != bool(model_name.strip()):
            raise LLMError(
                f"{provider_name} requires both its API key and model name.",
                code="PROVIDER_NOT_CONFIGURED",
            )

    providers: list[tuple[LLMProvider, str]] = []
    if settings.GEMINI_API_KEY.strip() and settings.GEMINI_MODEL.strip():
        providers.append(
            (
                GeminiProvider(
                    api_key=settings.GEMINI_API_KEY,
                    model_name=settings.GEMINI_MODEL,
                ),
                settings.GEMINI_MODEL.strip(),
            )
        )
    if settings.OPENROUTER_API_KEY.strip() and settings.OPENROUTER_MODEL.strip():
        providers.append(
            (
                OpenRouterProvider(
                    api_key=settings.OPENROUTER_API_KEY,
                    model_name=settings.OPENROUTER_MODEL,
                ),
                settings.OPENROUTER_MODEL.strip(),
            )
        )
    if settings.OLLAMA_MODEL.strip():
        providers.append((OllamaProvider(), settings.OLLAMA_MODEL.strip()))

    if not providers:
        return OllamaProvider()
    if len(providers) == 1:
        return providers[0][0]
    return FallbackProvider(providers)
