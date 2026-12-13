"""Unit tests for backend.rag.embedding_service."""

from __future__ import annotations

import asyncio
import math

import pytest

from backend.config import settings
from backend.rag.embedding_service import get_embedding_service


def _cosine_sim(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb)


def test_embedding_service_singleton_and_semantic_similarity() -> None:
    """get_embedding_service returns a singleton and produces 384-d semantic vectors."""
    s1 = get_embedding_service()
    s2 = get_embedding_service()
    assert s1 is s2
    assert s1.model_name == settings.RAG_EMBEDDING_MODEL

    assert s1.embed_texts([]) == []

    v_kin = s1.embed_query("Projectile motion under gravity follows a parabolic path.")
    v_rel = s1.embed_query("How does gravity affect projectile trajectories?")
    v_unrel = s1.embed_query("Sourdough bread fermentation requires wild yeast.")

    assert len(v_kin) == 384
    assert _cosine_sim(v_kin, v_rel) > _cosine_sim(v_kin, v_unrel)


def test_embedding_service_async_and_empty_query_validation() -> None:
    """Async embedding runs off the event loop and empty queries raise ValueError."""
    service = get_embedding_service()

    with pytest.raises(ValueError):
        service.embed_query("   ")

    async def _run() -> list[list[float]]:
        return await service.aembed_texts(["Vectors have magnitude and direction.", "Scalars have magnitude."])

    vectors = asyncio.run(_run())
    assert len(vectors) == 2
    assert len(vectors[0]) == 384
