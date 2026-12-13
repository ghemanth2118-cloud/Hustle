"""Singleton embedding service using config-driven local embeddings."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Sequence
from typing import Protocol

from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

try:
    from backend.config import settings
except ImportError:
    from config import settings


class EmbeddingBackend(Protocol):
    """Minimal protocol for pluggable embedding backends."""

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        """Encode texts into dense float vectors."""


class _OnnxMiniLmBackend:
    """Adapter around Chroma's ONNX all-MiniLM-L6-v2 implementation."""

    def __init__(self) -> None:
        self._ef = ONNXMiniLM_L6_V2()
        # Trigger eager one-time initialization under the singleton lock.
        self._ef(["warmup"])

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._ef(list(texts))
        return [[float(x) for x in vec] for vec in vectors]


class _SentenceTransformerBackend:
    """Optional SentenceTransformer backend for non-ONNX models when available."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return [[float(x) for x in vec] for vec in vectors]


def _build_backend(model_name: str) -> EmbeddingBackend:
    canonical = model_name.strip()
    if canonical in ("all-MiniLM-L6-v2", "sentence-transformers/all-MiniLM-L6-v2"):
        return _OnnxMiniLmBackend()
    return _SentenceTransformerBackend(canonical)


class EmbeddingService:
    """Thread-safe embedding service with async wrappers off the event loop."""

    def __init__(self, model_name: str | None = None, backend: EmbeddingBackend | None = None) -> None:
        self.model_name: str = (model_name or settings.RAG_EMBEDDING_MODEL).strip()
        self._backend: EmbeddingBackend = backend if backend is not None else _build_backend(self.model_name)

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed a sequence of document strings synchronously."""
        items = [t for t in texts]
        if not items:
            return []
        return self._backend.encode(items)

    def embed_query(self, query: str) -> list[float]:
        """Embed a single non-empty query string synchronously."""
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Query text must not be empty.")
        return self.embed_texts([cleaned])[0]

    async def aembed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed texts in a worker thread so the FastAPI event loop stays responsive."""
        return await asyncio.to_thread(self.embed_texts, list(texts))

    async def aembed_query(self, query: str) -> list[float]:
        """Embed a query in a worker thread so the FastAPI event loop stays responsive."""
        return await asyncio.to_thread(self.embed_query, query)


_LOCK = threading.Lock()
_SINGLETONS: dict[str, EmbeddingService] = {}


def get_embedding_service(model_name: str | None = None) -> EmbeddingService:
    """Return the cached singleton EmbeddingService for the configured model name."""
    target = (model_name or settings.RAG_EMBEDDING_MODEL).strip()
    if target in _SINGLETONS:
        return _SINGLETONS[target]
    with _LOCK:
        if target not in _SINGLETONS:
            _SINGLETONS[target] = EmbeddingService(model_name=target)
        return _SINGLETONS[target]
