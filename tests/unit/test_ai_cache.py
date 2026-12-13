"""Unit tests for backend.ai.cache."""

from __future__ import annotations

from backend.ai.cache import AICache, build_cache_key


def test_build_cache_key_changes_with_prompt_model_context_or_question() -> None:
    """Cache key depends on prompt_version, model_name, context, and question."""
    k1 = build_cache_key(
        prompt_version="v1",
        model_name="qwen2.5:1.5b",
        context="<chunk>A</chunk>",
        question="Q?",
    )
    k2 = build_cache_key(
        prompt_version="v2",
        model_name="qwen2.5:1.5b",
        context="<chunk>A</chunk>",
        question="Q?",
    )
    k3 = build_cache_key(
        prompt_version="v1",
        model_name="llama3.2:3b",
        context="<chunk>A</chunk>",
        question="Q?",
    )
    k4 = build_cache_key(
        prompt_version="v1",
        model_name="qwen2.5:1.5b",
        context="<chunk>B</chunk>",
        question="Q?",
    )
    assert len({k1, k2, k3, k4}) == 4


def test_ai_cache_get_set_and_eviction() -> None:
    """AICache stores, retrieves, and evicts oldest entry when full."""
    cache = AICache(max_entries=2)
    cache.set("k1", {"a": 1})
    cache.set("k2", {"b": 2})
    assert cache.get("k1") == {"a": 1}

    cache.set("k3", {"c": 3})
    assert cache.get("k1") is None
    assert cache.get("k2") == {"b": 2}
    assert cache.get("k3") == {"c": 3}
