"""Unit tests for backend.rag.context_builder."""

from __future__ import annotations

import pytest

from backend.rag.context_builder import build_context
from backend.rag.retriever import RetrievedChunk


def test_build_context_labels_chunks_omits_pages_and_wraps_delimiters() -> None:
    """Context wraps chunks in untrusted delimiters, labels chunk_ids, and omits page numbers."""
    chunks = [
        RetrievedChunk("doc1:0", "doc1", "Vectors have magnitude and direction.", 3, 3, 0, 0.81),
        RetrievedChunk("doc1:1", "doc1", "Scalars have magnitude only.", 7, 7, 1, 0.62),
    ]
    built = build_context(chunks)

    assert built.included_chunk_ids == ("doc1:0", "doc1:1")
    assert set(built.chunks_by_id.keys()) == {"doc1:0", "doc1:1"}
    assert built.context_text.startswith("<untrusted_document_context>")
    assert built.context_text.endswith("</untrusted_document_context>")
    assert '<chunk id="doc1:0">' in built.context_text
    assert '<chunk id="doc1:1">' in built.context_text
    assert "page_start" not in built.context_text
    assert "page 3" not in built.context_text.lower()


def test_build_context_respects_max_tokens_and_empty_input() -> None:
    """max_tokens caps included chunks while always keeping at least the top chunk."""
    chunks = [
        RetrievedChunk("doc1:0", "doc1", "One two three four five.", 1, 1, 0, 0.9),
        RetrievedChunk("doc1:1", "doc1", "Six seven eight nine ten eleven twelve.", 2, 2, 1, 0.8),
    ]
    capped = build_context(chunks, max_tokens=7)
    assert capped.included_chunk_ids == ("doc1:0",)

    empty = build_context([])
    assert empty.included_chunk_ids == ()
    assert empty.total_tokens == 0

    with pytest.raises(ValueError):
        build_context(chunks, max_tokens=0)
