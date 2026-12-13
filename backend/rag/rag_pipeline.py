"""End-to-end semantic RAG pipeline (indexing, retrieval, context, citations, deletion)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

try:
    from backend.config import (
        RAG_CHUNK_OVERLAP_TOKENS,
        RAG_CHUNK_SIZE_TOKENS,
        RAG_TOP_K,
        settings,
    )
    from backend.rag.chunker import chunk_document
    from backend.rag.citation_service import Citation, build_citations, cited_pages
    from backend.rag.context_builder import BuiltContext, build_context
    from backend.rag.document_loader import load_pdf
    from backend.rag.embedding_service import EmbeddingService, get_embedding_service
    from backend.rag.retriever import RetrievalResult, RetrievedChunk, Retriever, SemanticRetriever
    from backend.rag.text_cleaner import clean_document
    from backend.rag.vector_store import ChromaVectorStore
except ImportError:
    from config import (
        RAG_CHUNK_OVERLAP_TOKENS,
        RAG_CHUNK_SIZE_TOKENS,
        RAG_TOP_K,
        settings,
    )
    from rag.chunker import chunk_document
    from rag.citation_service import Citation, build_citations, cited_pages
    from rag.context_builder import BuiltContext, build_context
    from rag.document_loader import load_pdf
    from rag.embedding_service import EmbeddingService, get_embedding_service
    from rag.retriever import RetrievalResult, RetrievedChunk, Retriever, SemanticRetriever
    from rag.text_cleaner import clean_document
    from rag.vector_store import ChromaVectorStore


@dataclass(frozen=True)
class IndexResult:
    """Result returned after indexing a PDF document."""

    document_id: str
    filename: str | None
    status: str
    page_count: int
    chunk_count: int
    embedding_model: str


@dataclass(frozen=True)
class RagRetrievalOutput:
    """Retrieval output with relevance status, labeled context, and chunk citations."""

    query: str
    document_id: str
    status: str
    best_score: float
    chunks: tuple[RetrievedChunk, ...]
    context: BuiltContext | None
    citations: tuple[Citation, ...]
    pages: tuple[int, ...]


@dataclass(frozen=True)
class DeleteDocumentResult:
    """Result returned after deleting a document's vectors."""

    document_id: str
    deleted_vectors: int
    deleted: bool


class RagPipeline:
    """Coordinates PDF loading, chunking, embedding, Chroma storage, and semantic retrieval."""

    def __init__(
        self,
        *,
        persist_directory: str | Path | None = None,
        collection_name: str | None = None,
        embedding_model: str | None = None,
        min_relevance_score: float | None = None,
        chunk_size: int = RAG_CHUNK_SIZE_TOKENS,
        chunk_overlap: int = RAG_CHUNK_OVERLAP_TOKENS,
        retriever: Retriever | None = None,
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_service: EmbeddingService = get_embedding_service(embedding_model)
        self.vector_store = ChromaVectorStore(
            persist_directory=persist_directory or settings.RAG_CHROMA_DIR,
            collection_name=collection_name or settings.RAG_COLLECTION_NAME,
            embedding_model=self.embedding_service.model_name,
        )
        self.retriever: Retriever = (
            retriever
            if retriever is not None
            else SemanticRetriever(
                self.embedding_service,
                self.vector_store,
                min_relevance_score=min_relevance_score,
            )
        )

    def index_pdf(self, file_bytes: bytes, *, filename: str | None = None) -> IndexResult:
        """Load, clean, chunk, embed, and store a PDF; no-op if already indexed."""
        loaded = load_pdf(file_bytes, filename=filename)
        if self.vector_store.has_document(loaded.document_id):
            return IndexResult(
                document_id=loaded.document_id,
                filename=filename,
                status="already_indexed",
                page_count=loaded.page_count,
                chunk_count=0,
                embedding_model=self.embedding_service.model_name,
            )

        cleaned = clean_document(loaded)
        chunks = chunk_document(
            cleaned,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        embeddings = self.embedding_service.embed_texts([c.text for c in chunks])
        status = self.vector_store.add_document_chunks(loaded.document_id, chunks, embeddings)
        return IndexResult(
            document_id=loaded.document_id,
            filename=filename,
            status=status,
            page_count=loaded.page_count,
            chunk_count=len(chunks),
            embedding_model=self.embedding_service.model_name,
        )

    async def aindex_pdf(self, file_bytes: bytes, *, filename: str | None = None) -> IndexResult:
        """Asynchronously index a PDF off the FastAPI event loop."""
        return await asyncio.to_thread(self.index_pdf, file_bytes, filename=filename)

    def _assemble_output(
        self,
        retrieval: RetrievalResult,
        *,
        max_context_tokens: int | None,
    ) -> RagRetrievalOutput:
        if retrieval.status == "insufficient_evidence":
            return RagRetrievalOutput(
                query=retrieval.query,
                document_id=retrieval.document_id,
                status="insufficient_evidence",
                best_score=retrieval.best_score,
                chunks=retrieval.chunks,
                context=None,
                citations=(),
                pages=(),
            )

        built = build_context(retrieval.chunks, max_tokens=max_context_tokens)
        citations = tuple(build_citations(built.included_chunk_ids, built.chunks_by_id))
        pages = tuple(cited_pages(citations))
        return RagRetrievalOutput(
            query=retrieval.query,
            document_id=retrieval.document_id,
            status="ok",
            best_score=retrieval.best_score,
            chunks=retrieval.chunks,
            context=built,
            citations=citations,
            pages=pages,
        )

    def retrieve_context(
        self,
        query: str,
        document_id: str,
        *,
        top_k: int = RAG_TOP_K,
        min_relevance_score: float | None = None,
        max_context_tokens: int | None = None,
    ) -> RagRetrievalOutput:
        """Retrieve relevant chunks, check relevance threshold, and assemble context/citations."""
        retrieval = self.retriever.retrieve(
            query,
            document_id,
            top_k=top_k,
            min_relevance_score=min_relevance_score,
        )
        return self._assemble_output(retrieval, max_context_tokens=max_context_tokens)

    async def aretrieve_context(
        self,
        query: str,
        document_id: str,
        *,
        top_k: int = RAG_TOP_K,
        min_relevance_score: float | None = None,
        max_context_tokens: int | None = None,
    ) -> RagRetrievalOutput:
        """Asynchronously retrieve relevant chunks and assemble context off the event loop."""
        retrieval = await self.retriever.aretrieve(
            query,
            document_id,
            top_k=top_k,
            min_relevance_score=min_relevance_score,
        )
        return self._assemble_output(retrieval, max_context_tokens=max_context_tokens)

    def delete_document(self, document_id: str) -> DeleteDocumentResult:
        """Delete all indexed vectors for a document."""
        removed = self.vector_store.delete_document(document_id)
        return DeleteDocumentResult(
            document_id=document_id,
            deleted_vectors=removed,
            deleted=removed > 0,
        )

    async def adelete_document(self, document_id: str) -> DeleteDocumentResult:
        """Asynchronously delete all indexed vectors for a document."""
        removed = await self.vector_store.adelete_document(document_id)
        return DeleteDocumentResult(
            document_id=document_id,
            deleted_vectors=removed,
            deleted=removed > 0,
        )
