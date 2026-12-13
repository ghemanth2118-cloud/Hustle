"""Unit tests for backend.ai.ollama_provider using httpx.MockTransport."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from backend.ai.llm_client import (
    GenerationTimeout,
    LLMChatRequest,
    ModelNotPulled,
    OllamaUnavailable,
)
from backend.ai.model_registry import ModelRegistry
from backend.ai.ollama_provider import OllamaProvider


def test_ollama_provider_health_reports_reachable_and_model_separately() -> None:
    """health() reports server_reachable=True, model_available=False when model is not pulled."""
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(200, json={"models": [{"name": "other:latest"}]})

    provider = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        transport=httpx.MockTransport(handler),
    )
    status = asyncio.run(provider.health())
    assert status.server_reachable is True
    assert status.model_available is False
    assert status.available_models == ["other:latest"]


def test_ollama_provider_chat_retries_transient_errors_and_tracks_warmup() -> None:
    """Retries transient 503/connection errors up to max_retries and sends format + stream=false."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        body = json.loads(request.content.decode("utf-8"))
        assert body["stream"] is False
        assert body["format"] == "json"
        if calls < 3:
            return httpx.Response(503, json={"error": "loading"})
        return httpx.Response(200, json={"model": "qwen2.5:1.5b", "message": {"content": '{"ok":true}'}})

    provider = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        max_retries=2,
        transport=httpx.MockTransport(handler),
    )
    req = LLMChatRequest(
        system_prompt="sys",
        user_prompt="usr",
        model="qwen2.5:1.5b",
        temperature=0.1,
        json_schema="json",
        timeout_s=30.0,
    )
    resp = asyncio.run(provider.chat(req))
    assert calls == 3
    assert resp.raw_text == '{"ok":true}'
    assert provider._warmed_up is True


def test_ollama_provider_raises_typed_errors() -> None:
    """404 raises ModelNotPulled, timeout raises GenerationTimeout, connect error raises OllamaUnavailable."""
    def handler_404(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "model not found"})

    p404 = OllamaProvider(
        registry=ModelRegistry(primary_model="missing:model"),
        transport=httpx.MockTransport(handler_404),
    )
    req = LLMChatRequest("s", "u", "missing:model", 0.1, "json", 10.0)
    with pytest.raises(ModelNotPulled):
        asyncio.run(p404.chat(req))

    def handler_timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    p_to = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        transport=httpx.MockTransport(handler_timeout),
    )
    with pytest.raises(GenerationTimeout):
        asyncio.run(p_to.chat(req))

    def handler_conn(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    p_conn = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        max_retries=1,
        transport=httpx.MockTransport(handler_conn),
    )
    with pytest.raises(OllamaUnavailable):
        asyncio.run(p_conn.chat(req))
