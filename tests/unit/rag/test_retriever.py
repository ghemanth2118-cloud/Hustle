"""Unit tests for backend.rag.retriever."""

from __future__ import annotations

import asyncio
from pathlib import Path

from backend.rag.chunker import DocumentChunk
from backend.rag.embedding_service import get_embedding_service
from backend.rag.retriever import SemanticRetriever
from backend.rag.vector_store import ChromaVectorStore


def test_retriever_returns_relevant_scores_and_threshold_gate(tmp_path: Path) -> None:
    """Retriever ranks relevant chunks highest and marks unrelated queries insufficient_evidence."""
    emb = get_embedding_service()
    store = ChromaVectorStore(
        persist_directory=tmp_path / "chroma",
        collection_name="ret_test",
        embedding_model=emb.model_name,
    )
    doc_id = "c" * 64
    chunks = [
        DocumentChunk(f"{doc_id}:0", doc_id, "Projectile motion combines constant horizontal velocity and vertical free fall.", 1, 1, 0, 10),
        DocumentChunk(f"{doc_id}:1", doc_id, "Newton's second law states force equals mass times acceleration.", 2, 2, 1, 10),
    ]
    store.add_document_chunks(doc_id, chunks, emb.embed_texts([c.text for c in chunks]))

    retriever = SemanticRetriever(emb, store, min_relevance_score=0.25)
    relevant = retriever.retrieve("What happens to horizontal velocity in projectile motion?", doc_id, top_k=2)
    assert relevant.status == "ok"
    assert relevant.has_sufficient_evidence is True
    assert relevant.chunks[0].chunk_id == f"{doc_id}:0"
    assert relevant.best_score >= 0.25

    unrelated = retriever.retrieve("How do you bake chocolate chip cookies at 350 degrees?", doc_id, top_k=2)
    assert unrelated.status == "insufficient_evidence"
    assert unrelated.has_sufficient_evidence is False
    assert unrelated.best_score < 0.25


def test_retriever_async_path(tmp_path: Path) -> None:
    """aretrieve executes cleanly off the event loop."""
    emb = get_embedding_service()
    store = ChromaVectorStore(
        persist_directory=tmp_path / "chroma_async",
        collection_name="ret_async",
        embedding_model=emb.model_name,
    )
    doc_id = "d" * 64
    chunks = [DocumentChunk(f"{doc_id}:0", doc_id, "Displacement is a vector quantity with direction.", 1, 1, 0, 7)]
    store.add_document_chunks(doc_id, chunks, emb.embed_texts([c.text for c in chunks]))

    retriever = SemanticRetriever(emb, store)
    res = asyncio.run(retriever.aretrieve("Is displacement a vector?", doc_id, top_k=1))
    assert res.status == "ok"
    assert len(res.chunks) == 1
