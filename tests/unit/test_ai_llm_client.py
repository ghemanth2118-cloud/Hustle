"""Unit tests for backend.ai.llm_client."""

from __future__ import annotations

from backend.ai.llm_client import (
    GenerationTimeout,
    InvalidModelOutput,
    LLMChatRequest,
    LLMChatResponse,
    LLMError,
    LLMHealthStatus,
    ModelNotPulled,
    OllamaUnavailable,
)


def test_llm_error_hierarchy_and_codes() -> None:
    """Typed LLM errors inherit from LLMError and expose distinct codes."""
    errors = [
        OllamaUnavailable(),
        ModelNotPulled(),
        GenerationTimeout(),
        InvalidModelOutput(),
    ]
    assert all(isinstance(err, LLMError) for err in errors)
    assert [err.code for err in errors] == [
        "OLLAMA_UNAVAILABLE",
        "MODEL_NOT_PULLED",
        "GENERATION_TIMEOUT",
        "INVALID_MODEL_OUTPUT",
    ]


def test_llm_dataclasses() -> None:
    """Request, response, and health dataclasses preserve fields cleanly."""
    req = LLMChatRequest(
        system_prompt="sys",
        user_prompt="usr",
        model="qwen2.5:1.5b",
        temperature=0.1,
        json_schema="json",
        timeout_s=120.0,
    )
    resp = LLMChatResponse(raw_text='{"ok":true}', model=req.model, provider="ollama")
    health = LLMHealthStatus(
        server_reachable=True,
        model_available=False,
        model_name=req.model,
        available_models=[],
        detail="Model not pulled.",
    )
    assert resp.used_fallback is False
    assert health.server_reachable is True
    assert health.model_available is False
