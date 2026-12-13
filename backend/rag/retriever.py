"""Semantic retriever with document isolation, score thresholding, and extensible interfaces."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

try:
    from backend.config import RAG_TOP_K, settings
    from backend.rag.embedding_service import EmbeddingService
    from backend.rag.vector_store import ChromaVectorStore, VectorSearchMatch
except ImportError:
    from config import RAG_TOP_K, settings
    from rag.embedding_service import EmbeddingService
    from rag.vector_store import ChromaVectorStore, VectorSearchMatch


@dataclass(frozen=True)
class RetrievedChunk:
    """Retrieved chunk with similarity score and source page provenance."""

    chunk_id: str
    document_id: str
    text: str
    page_start: int
    page_end: int
    chunk_index: int
    score: float
    retrieval_method: str = "semantic"


@dataclass(frozen=True)
class RetrievalResult:
    """Outcome of retrieving chunks for a query within a single document."""

    query: str
    document_id: str
    chunks: tuple[RetrievedChunk, ...]
    best_score: float
    has_sufficient_evidence: bool
    status: str


class SparseRetriever(Protocol):
    """Extension point for future lexical/hybrid retrieval (not implemented in v1)."""

    def search(self, query: str, document_id: str, *, top_k: int) -> list[RetrievedChunk]:
        """Return lexically matched chunks for a document."""


class Reranker(Protocol):
    """Extension point for future cross-encoder reranking (not implemented in v1)."""

    def rerank(self, query: str, chunks: Sequence[RetrievedChunk], *, top_k: int) -> list[RetrievedChunk]:
        """Reorder candidate chunks by relevance to query."""


class Retriever(Protocol):
    """Abstract retriever protocol allowing future hybrid + reranking implementations."""

    def retrieve(
        self,
        query: str,
        document_id: str,
        *,
        top_k: int = RAG_TOP_K,
        min_relevance_score: float | None = None,
    ) -> RetrievalResult:
        """Retrieve relevant chunks synchronously."""

    async def aretrieve(
        self,
        query: str,
        document_id: str,
        *,
        top_k: int = RAG_TOP_K,
        min_relevance_score: float | None = None,
    ) -> RetrievalResult:
        """Retrieve relevant chunks asynchronously off the event loop."""


def _to_retrieved_chunks(matches: Sequence[VectorSearchMatch]) -> tuple[RetrievedChunk, ...]:
    return tuple(
        RetrievedChunk(
            chunk_id=m.chunk_id,
            document_id=m.document_id,
            text=m.text,
            page_start=m.page_start,
            page_end=m.page_end,
            chunk_index=m.chunk_index,
            score=m.score,
            retrieval_method="semantic",
        )
        for m in matches
    )


class SemanticRetriever:
    """Dense cosine-similarity retriever filtered strictly by document_id."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: ChromaVectorStore,
        *,
        min_relevance_score: float | None = None,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.min_relevance_score = (
            settings.MIN_RELEVANCE_SCORE
            if min_relevance_score is None
            else float(min_relevance_score)
        )

    def _build_result(
        self,
        query: str,
        document_id: str,
        matches: Sequence[VectorSearchMatch],
        threshold: float,
    ) -> RetrievalResult:
        chunks = _to_retrieved_chunks(matches)
        best_score = chunks[0].score if chunks else 0.0
        sufficient = bool(chunks) and best_score >= threshold
        return RetrievalResult(
            query=query,
            document_id=document_id,
            chunks=chunks,
            best_score=best_score,
            has_sufficient_evidence=sufficient,
            status="ok" if sufficient else "insufficient_evidence",
        )

    def retrieve(
        self,
        query: str,
        document_id: str,
        *,
        top_k: int = RAG_TOP_K,
        min_relevance_score: float | None = None,
    ) -> RetrievalResult:
        """Embed query and retrieve top_k chunks for document_id."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("Query must not be empty.")
        doc_id = document_id.strip()
        if not doc_id:
            raise ValueError("document_id must not be empty.")

        threshold = (
            self.min_relevance_score
            if min_relevance_score is None
            else float(min_relevance_score)
        )
        query_vec = self.embedding_service.embed_query(cleaned_query)
        matches = self.vector_store.query(doc_id, query_vec, top_k=top_k)
        return self._build_result(cleaned_query, doc_id, matches, threshold)

    async def aretrieve(
        self,
        query: str,
        document_id: str,
        *,
        top_k: int = RAG_TOP_K,
        min_relevance_score: float | None = None,
    ) -> RetrievalResult:
        """Asynchronously embed query and retrieve chunks off the event loop."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("Query must not be empty.")
        doc_id = document_id.strip()
        if not doc_id:
            raise ValueError("document_id must not be empty.")

        threshold = (
            self.min_relevance_score
            if min_relevance_score is None
            else float(min_relevance_score)
        )
        query_vec = await self.embedding_service.aembed_query(cleaned_query)
        matches = await self.vector_store.aquery(doc_id, query_vec, top_k=top_k)
        return self._build_result(cleaned_query, doc_id, matches, threshold)
