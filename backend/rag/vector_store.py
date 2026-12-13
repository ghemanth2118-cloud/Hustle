"""ChromaDB PersistentClient vector store with cosine distance and document isolation."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import chromadb

try:
    from backend.config import settings
    from backend.rag.chunker import DocumentChunk
except ImportError:
    from config import settings
    from rag.chunker import DocumentChunk


class VectorStoreError(RuntimeError):
    """Base error for vector store operations."""


class EmbeddingModelMismatchError(VectorStoreError):
    """Raised when opening a collection created with a different embedding model."""


@dataclass(frozen=True)
class VectorSearchMatch:
    """Single vector search result with cosine similarity score and metadata."""

    chunk_id: str
    document_id: str
    text: str
    page_start: int
    page_end: int
    chunk_index: int
    score: float
    distance: float


class ChromaVectorStore:
    """Persistent ChromaDB store enforcing single-model collections and document filtering."""

    def __init__(
        self,
        *,
        persist_directory: str | Path | None = None,
        collection_name: str | None = None,
        embedding_model: str | None = None,
    ) -> None:
        self.persist_directory = str(persist_directory or settings.RAG_CHROMA_DIR)
        self.collection_name = (collection_name or settings.RAG_COLLECTION_NAME).strip()
        self.embedding_model = (embedding_model or settings.RAG_EMBEDDING_MODEL).strip()

        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=self.persist_directory)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={
                "hnsw:space": "cosine",
                "embedding_model": self.embedding_model,
            },
        )
        stored_model = (self._collection.metadata or {}).get("embedding_model")
        if stored_model != self.embedding_model:
            raise EmbeddingModelMismatchError(
                f"Collection {self.collection_name!r} was created with embedding model "
                f"{stored_model!r}; refusing to mix with {self.embedding_model!r}."
            )

    @property
    def collection_metadata(self) -> dict[str, object]:
        """Return collection metadata stored in ChromaDB."""
        return dict(self._collection.metadata or {})

    def has_document(self, document_id: str) -> bool:
        """Return True if at least one vector exists for document_id."""
        doc_id = document_id.strip()
        if not doc_id:
            raise ValueError("document_id must not be empty.")
        res = self._collection.get(where={"document_id": doc_id}, limit=1, include=[])
        return bool(res and res.get("ids"))

    def add_document_chunks(
        self,
        document_id: str,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> str:
        """Store document chunks unless document_id is already indexed (no-op)."""
        doc_id = document_id.strip()
        if not doc_id:
            raise ValueError("document_id must not be empty.")
        if self.has_document(doc_id):
            return "already_indexed"
        if not chunks:
            raise ValueError("Cannot index an empty chunk list.")
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have identical length.")
        if any(c.document_id != doc_id for c in chunks):
            raise ValueError("All chunks must match the target document_id.")

        self._collection.add(
            ids=[c.chunk_id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=[[float(x) for x in emb] for emb in embeddings],
            metadatas=[
                {
                    "document_id": c.document_id,
                    "page_start": int(c.page_start),
                    "page_end": int(c.page_end),
                    "chunk_index": int(c.chunk_index),
                    "token_count": int(c.token_count),
                }
                for c in chunks
            ],
        )
        return "indexed"

    def query(
        self,
        document_id: str,
        query_embedding: Sequence[float],
        *,
        top_k: int = 5,
    ) -> list[VectorSearchMatch]:
        """Query top_k chunks strictly filtered by document_id, returning cosine similarity scores."""
        doc_id = document_id.strip()
        if not doc_id:
            raise ValueError("document_id filter is required for retrieval.")
        if top_k <= 0:
            raise ValueError("top_k must be positive.")

        existing = self._collection.get(where={"document_id": doc_id}, include=[])
        doc_chunk_count = len(existing.get("ids") or [])
        if doc_chunk_count == 0:
            return []

        n_results = min(top_k, doc_chunk_count)
        raw = self._collection.query(
            query_embeddings=[[float(x) for x in query_embedding]],
            n_results=n_results,
            where={"document_id": doc_id},
            include=["documents", "metadatas", "distances"],
        )

        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        dists = (raw.get("distances") or [[]])[0]

        matches: list[VectorSearchMatch] = []
        for cid, text, meta, dist in zip(ids, docs, metas, dists, strict=True):
            distance = float(dist)
            score = max(-1.0, min(1.0, 1.0 - distance))
            matches.append(
                VectorSearchMatch(
                    chunk_id=str(cid),
                    document_id=str(meta["document_id"]),
                    text=str(text),
                    page_start=int(meta["page_start"]),
                    page_end=int(meta["page_end"]),
                    chunk_index=int(meta["chunk_index"]),
                    score=score,
                    distance=distance,
                )
            )

        matches.sort(key=lambda m: (-m.score, m.chunk_index, m.chunk_id))
        return matches

    def delete_document(self, document_id: str) -> int:
        """Delete all vectors belonging to document_id and return count removed."""
        doc_id = document_id.strip()
        if not doc_id:
            raise ValueError("document_id must not be empty.")
        existing = self._collection.get(where={"document_id": doc_id}, include=[])
        ids = list(existing.get("ids") or [])
        if not ids:
            return 0
        self._collection.delete(where={"document_id": doc_id})
        return len(ids)

    async def ahas_document(self, document_id: str) -> bool:
        """Async wrapper for has_document off the event loop."""
        return await asyncio.to_thread(self.has_document, document_id)

    async def aadd_document_chunks(
        self,
        document_id: str,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> str:
        """Async wrapper for add_document_chunks off the event loop."""
        return await asyncio.to_thread(self.add_document_chunks, document_id, chunks, embeddings)

    async def aquery(
        self,
        document_id: str,
        query_embedding: Sequence[float],
        *,
        top_k: int = 5,
    ) -> list[VectorSearchMatch]:
        """Async wrapper for query off the event loop."""
        return await asyncio.to_thread(self.query, document_id, query_embedding, top_k=top_k)

    async def adelete_document(self, document_id: str) -> int:
        """Async wrapper for delete_document off the event loop."""
        return await asyncio.to_thread(self.delete_document, document_id)
