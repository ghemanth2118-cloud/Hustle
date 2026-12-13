from __future__ import annotations

import asyncio

import httpx
import pytest

from backend.ai.generation_service import GenerationService
from backend.ai.hosted_provider import (
    FallbackProvider,
    GeminiProvider,
    OpenRouterProvider,
)
from backend.ai.llm_client import LLMChatRequest, LLMError
from backend.ai.provider_factory import create_generation_provider
from backend.config import settings


def _request() -> LLMChatRequest:
    return LLMChatRequest(
        system_prompt="Return JSON.",
        user_prompt="Answer the question.",
        model="model-a",
        temperature=0.1,
        json_schema={"type": "object"},
    )


def test_gemini_sends_api_key_in_header_and_parses_content() -> None:
    api_key = "gemini-test-secret"
    observed: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        observed["url"] = str(request.url)
        observed["api_key"] = request.headers["x-goog-api-key"]
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": '{"ok":true}'}]}}]},
        )

    provider = GeminiProvider(
        api_key=api_key,
        model_name="gemini-test-model",
        transport=httpx.MockTransport(handler),
    )
    response = asyncio.run(provider.chat(_request()))

    assert response.raw_text == '{"ok":true}'
    assert response.provider == "gemini"
    assert observed["api_key"] == api_key
    assert api_key not in observed["url"]
    assert "/v1beta/models/model-a:generateContent" in observed["url"]


def test_openrouter_rejection_does_not_expose_api_key() -> None:
    api_key = "openrouter-test-secret"

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text=f"Invalid token: {api_key}")

    provider = OpenRouterProvider(
        api_key=api_key,
        model_name="openrouter-test-model",
        transport=httpx.MockTransport(handler),
    )

    try:
        asyncio.run(provider.chat(_request()))
    except LLMError as exc:
        assert api_key not in str(exc)
        assert exc.code == "PROVIDER_AUTH_FAILED"
    else:
        raise AssertionError("Expected provider authentication to fail.")


def test_fallback_provider_uses_secondary_model_after_primary_failure() -> None:
    primary_key = "gemini-test-secret"
    fallback_key = "openrouter-test-secret"
    observed: dict[str, str] = {}

    def gemini_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    def openrouter_handler(request: httpx.Request) -> httpx.Response:
        observed["authorization"] = request.headers["Authorization"]
        observed["url"] = str(request.url)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": '{"ok":true}'}}
                ]
            },
        )

    primary = GeminiProvider(
        api_key=primary_key,
        model_name="gemini-model",
        transport=httpx.MockTransport(gemini_handler),
    )
    fallback = OpenRouterProvider(
        api_key=fallback_key,
        model_name="openrouter-model",
        transport=httpx.MockTransport(openrouter_handler),
    )
    provider = FallbackProvider(
        [(primary, "gemini-model"), (fallback, "openrouter-model")]
    )
    response = asyncio.run(provider.chat(_request()))

    assert response.model == "openrouter-model"
    assert response.provider == "openrouter"
    assert response.used_fallback is True
    assert response.fallback_reason == "PROVIDER_UNAVAILABLE"
    assert observed["authorization"] == f"Bearer {fallback_key}"
    assert fallback_key not in observed["url"]
    assert "/api/v1/chat/completions" in observed["url"]


def test_provider_factory_rejects_partial_hosted_configuration(monkeypatch) -> None:
    secret = "test-only-secret"
    monkeypatch.setattr(settings, "GEMINI_API_KEY", secret)
    monkeypatch.setattr(settings, "GEMINI_MODEL", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_MODEL", "")
    monkeypatch.setattr(settings, "OLLAMA_MODEL", "")

    with pytest.raises(LLMError) as error:
        create_generation_provider()
    assert error.value.code == "PROVIDER_NOT_CONFIGURED"
    assert secret not in str(error.value)


def test_generation_service_selects_gemini_with_openrouter_fallback(monkeypatch) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "gemini-test-secret")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-test-model")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "openrouter-test-secret")
    monkeypatch.setattr(settings, "OPENROUTER_MODEL", "openrouter-test-model")
    monkeypatch.setattr(settings, "OLLAMA_MODEL", "")

    service = GenerationService()

    assert isinstance(service.provider, FallbackProvider)
    assert service.model_name == "gemini-test-model"
