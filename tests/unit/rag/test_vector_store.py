"""Unit tests for backend.rag.vector_store."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.rag.chunker import DocumentChunk
from backend.rag.embedding_service import get_embedding_service
from backend.rag.vector_store import ChromaVectorStore, EmbeddingModelMismatchError


def test_vector_store_index_idempotency_isolation_and_delete(tmp_path: Path) -> None:
    """Stores cosine metadata, skips duplicate indexing, isolates by document_id, and deletes cleanly."""
    emb = get_embedding_service()
    store = ChromaVectorStore(
        persist_directory=tmp_path / "chroma",
        collection_name="test_docs",
        embedding_model=emb.model_name,
    )
    assert store.collection_metadata["hnsw:space"] == "cosine"
    assert store.collection_metadata["embedding_model"] == emb.model_name

    doc_a = "a" * 64
    doc_b = "b" * 64
    chunks_a = [
        DocumentChunk(f"{doc_a}:0", doc_a, "Projectile motion has horizontal and vertical velocity.", 1, 1, 0, 8),
        DocumentChunk(f"{doc_a}:1", doc_a, "Acceleration due to gravity acts vertically downward.", 2, 2, 1, 8),
    ]
    chunks_b = [
        DocumentChunk(f"{doc_b}:0", doc_b, "Photosynthesis converts sunlight into chemical energy.", 1, 1, 0, 7),
    ]

    vecs_a = emb.embed_texts([c.text for c in chunks_a])
    vecs_b = emb.embed_texts([c.text for c in chunks_b])

    assert store.add_document_chunks(doc_a, chunks_a, vecs_a) == "indexed"
    assert store.add_document_chunks(doc_a, chunks_a, vecs_a) == "already_indexed"
    assert store.add_document_chunks(doc_b, chunks_b, vecs_b) == "indexed"

    q_vec = emb.embed_query("Which direction does gravity accelerate a projectile?")
    matches_a = store.query(doc_a, q_vec, top_k=5)
    assert len(matches_a) == 2
    assert all(m.document_id == doc_a for m in matches_a)
    assert matches_a[0].score > 0.3

    # Querying doc_b must never return doc_a chunks
    matches_b = store.query(doc_b, q_vec, top_k=5)
    assert len(matches_b) == 1
    assert matches_b[0].document_id == doc_b

    # Delete doc_a removes every vector for doc_a only
    assert store.delete_document(doc_a) == 2
    assert store.has_document(doc_a) is False
    assert store.query(doc_a, q_vec, top_k=5) == []
    assert store.has_document(doc_b) is True


def test_vector_store_refuses_mixed_embedding_models(tmp_path: Path) -> None:
    """Re-opening a collection with a different embedding model raises EmbeddingModelMismatchError."""
    chroma_dir = tmp_path / "chroma_mix"
    ChromaVectorStore(
        persist_directory=chroma_dir,
        collection_name="shared",
        embedding_model="all-MiniLM-L6-v2",
    )

    with pytest.raises(EmbeddingModelMismatchError):
        ChromaVectorStore(
            persist_directory=chroma_dir,
            collection_name="shared",
            embedding_model="bge-small-en-v1.5",
        )
