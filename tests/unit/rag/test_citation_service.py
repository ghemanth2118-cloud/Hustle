"""Unit tests for backend.rag.citation_service."""

from __future__ import annotations

import pytest

from backend.rag.citation_service import InvalidCitationError, build_citations, cited_pages
from backend.rag.retriever import RetrievedChunk


def test_build_citations_maps_chunk_metadata_and_deduplicates() -> None:
    """Citations preserve order, deduplicate ids, and map exact page ranges."""
    chunks = [
        RetrievedChunk("doc1:0", "doc1", "Vectors have both magnitude and direction.", 2, 2, 0, 0.85),
        RetrievedChunk("doc1:3", "doc1", "Projectile motion vertical acceleration is g.", 5, 6, 3, 0.72),
    ]
    citations = build_citations(["doc1:3", "doc1:0", "doc1:3"], chunks)

    assert [c.chunk_id for c in citations] == ["doc1:3", "doc1:0"]
    assert citations[0].page_start == 5
    assert citations[0].page_end == 6
    assert citations[1].page_start == 2
    assert citations[1].page_end == 2
    assert cited_pages(citations) == [2, 5, 6]


def test_build_citations_rejects_unknown_chunk_id() -> None:
    """Unknown or hallucinated chunk_ids raise InvalidCitationError."""
    chunks = [
        RetrievedChunk("doc1:0", "doc1", "Vectors have magnitude.", 1, 1, 0, 0.8),
    ]
    with pytest.raises(InvalidCitationError):
        build_citations(["doc1:0", "doc1:999"], chunks)
