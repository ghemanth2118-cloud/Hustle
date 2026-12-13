"""Unit tests (MockTransport) and live Ollama integration test for generation_service."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from backend.ai.generation_service import GenerationService
from backend.ai.llm_client import InvalidModelOutput
from backend.ai.model_registry import ModelRegistry
from backend.ai.ollama_provider import OllamaProvider


def test_generation_service_caches_and_retries_invalid_output() -> None:
    """Retries invalid JSON/chunk_id up to max_retries and caches validated responses."""
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            # First attempt cites an unretrieved chunk_id -> triggers retry
            bad = {
                "direct_answer": "Velocity is constant.",
                "explanation": "No horizontal force acts.",
                "supporting_chunk_ids": ["hallucinated_id"],
                "confidence": "high",
            }
            return httpx.Response(200, json={"model": "qwen2.5:1.5b", "message": {"content": json.dumps(bad)}})

        good = {
            "direct_answer": "Horizontal velocity stays constant.",
            "explanation": "Horizontal acceleration is zero when air resistance is neglected.",
            "supporting_chunk_ids": ["c1"],
            "confidence": "high",
        }
        return httpx.Response(200, json={"model": "qwen2.5:1.5b", "message": {"content": json.dumps(good)}})

    provider = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        max_retries=2,
        transport=httpx.MockTransport(handler),
    )
    service = GenerationService(provider=provider, model_name="qwen2.5:1.5b", max_retries=2)

    ctx = '<untrusted_document_context>\n<chunk id="c1">Horizontal velocity is constant.</chunk>\n</untrusted_document_context>'
    res1 = asyncio.run(
        service.generate_grounded_answer(
            question="What happens to horizontal velocity?",
            context=ctx,
            allowed_chunk_ids=["c1"],
        )
    )
    assert calls == 2
    assert res1.cached is False
    assert res1.evidence_status == "supported"
    assert res1.answer.supporting_chunk_ids == ["c1"]

    # Second identical call must hit cache (calls stays 2)
    res2 = asyncio.run(
        service.generate_grounded_answer(
            question="What happens to horizontal velocity?",
            context=ctx,
            allowed_chunk_ids=["c1"],
        )
    )
    assert calls == 2
    assert res2.cached is True
    assert res2.answer == res1.answer


def test_generation_service_exhausts_retries_on_persistent_invalid_output() -> None:
    """Raises InvalidModelOutput after max_retries exhausted."""
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"model": "qwen2.5:1.5b", "message": {"content": "not-json"}})

    provider = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        transport=httpx.MockTransport(handler),
    )
    service = GenerationService(provider=provider, model_name="qwen2.5:1.5b", max_retries=2)

    with pytest.raises(InvalidModelOutput):
        asyncio.run(
            service.generate_grounded_answer(
                question="Q?",
                context='<chunk id="c1">Text</chunk>',
                allowed_chunk_ids=["c1"],
            )
        )


def test_generation_service_real_ollama() -> None:
    """Real integration test against local Ollama; skips cleanly if Ollama is not running."""
    provider = OllamaProvider()
    try:
        models = asyncio.run(provider.list_models())
    except Exception as exc:
        pytest.skip(f"Ollama is not running: {exc}")

    if not models:
        pytest.skip("Ollama is running but no models are pulled.")

    chosen_model = models[0].name
    service = GenerationService(provider=provider, model_name=chosen_model)
    ctx = (
        "<untrusted_document_context>\n"
        '<chunk id="kin:5">In projectile motion, horizontal velocity remains constant '
        "because horizontal acceleration is zero when air resistance is neglected.</chunk>\n"
        "</untrusted_document_context>"
    )
    result = asyncio.run(
        service.generate_grounded_answer(
            question="Why does horizontal velocity remain constant in projectile motion?",
            context=ctx,
            allowed_chunk_ids=["kin:5"],
        )
    )
    assert result.cached is False
    assert result.used_fallback is False
    assert result.answer.supporting_chunk_ids == ["kin:5"]
    assert result.evidence_status in ("supported", "partially_supported")
