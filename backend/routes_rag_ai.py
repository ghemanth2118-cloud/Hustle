"""FastAPI routes for AI health/models and RAG indexing/querying/deletion."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

try:
    from backend.ai.generation_service import GenerationService
    from backend.ai.llm_client import (
        GenerationTimeout,
        InvalidModelOutput,
        LLMError,
        LLMProvider,
        ModelNotPulled,
        OllamaUnavailable,
        ProviderUnavailable,
    )
    from backend.ai.ollama_provider import OllamaProvider
    from backend.ai.provider_factory import create_generation_provider
    from backend.config import PDF_MAX_BYTES, RAG_TOP_K
    from backend.rag.document_loader import DocumentLoadError
    from backend.rag.qa_service import RagQaService
    from backend.rag.rag_pipeline import RagPipeline
except ImportError:
    from ai.generation_service import GenerationService
    from ai.llm_client import (
        GenerationTimeout,
        InvalidModelOutput,
        LLMError,
        LLMProvider,
        ModelNotPulled,
        OllamaUnavailable,
        ProviderUnavailable,
    )
    from ai.ollama_provider import OllamaProvider
    from ai.provider_factory import create_generation_provider
    from config import PDF_MAX_BYTES, RAG_TOP_K
    from rag.document_loader import DocumentLoadError
    from rag.qa_service import RagQaService
    from rag.rag_pipeline import RagPipeline

router = APIRouter()


class RagQueryRequest(BaseModel):
    """Request body for POST /rag/query."""

    document_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    top_k: int = Field(default=RAG_TOP_K, ge=1, le=20)


@lru_cache(maxsize=1)
def get_ollama_provider() -> OllamaProvider:
    """Return cached OllamaProvider instance."""
    return OllamaProvider()


@lru_cache(maxsize=1)
def get_generation_provider() -> LLMProvider:
    """Return the configured hosted-provider chain or local Ollama provider."""
    return create_generation_provider()


@lru_cache(maxsize=1)
def get_rag_pipeline() -> RagPipeline:
    """Return cached RagPipeline instance."""
    return RagPipeline()


@lru_cache(maxsize=1)
def get_qa_service() -> RagQaService:
    """Return cached RagQaService instance."""
    return RagQaService(
        rag_pipeline=get_rag_pipeline(),
        generation_service=GenerationService(provider=get_generation_provider()),
    )


def _raise_for_llm_error(exc: LLMError) -> None:
    if isinstance(exc, GenerationTimeout):
        raise HTTPException(
            status_code=504,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    if (
        isinstance(exc, (OllamaUnavailable, ModelNotPulled, ProviderUnavailable))
        or exc.code.startswith("PROVIDER_")
    ):
        raise HTTPException(
            status_code=503,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    if isinstance(exc, InvalidModelOutput):
        raise HTTPException(
            status_code=502,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    raise HTTPException(
        status_code=500,
        detail={"code": exc.code, "message": exc.message},
    ) from exc


@router.get("/ai/health")
async def ai_health() -> dict[str, Any]:
    """Report configured AI provider reachability and model availability."""
    try:
        status = await get_generation_provider().health()
    except LLMError as exc:
        return {
            "server_reachable": False,
            "model_available": False,
            "model_name": "",
            "available_models": [],
            "detail": exc.message,
        }
    return {
        "server_reachable": status.server_reachable,
        "model_available": status.model_available,
        "model_name": status.model_name,
        "available_models": status.available_models,
        "detail": status.detail,
    }


@router.get("/ai/models")
async def ai_models() -> dict[str, Any]:
    """List pulled models from Ollama."""
    provider = get_ollama_provider()
    try:
        models = await provider.list_models()
    except LLMError as exc:
        _raise_for_llm_error(exc)

    return {
        "primary_model": provider.registry.primary_model,
        "models": [
            {
                "name": m.name,
                "provider": m.provider,
                "size_bytes": m.size_bytes,
                "family": m.family,
                "parameter_size": m.parameter_size,
                "quantization_level": m.quantization_level,
            }
            for m in models
        ],
    }


@router.post("/rag/index")
async def rag_index(file: UploadFile = File(...)) -> dict[str, Any]:
    """Validate, chunk, embed, and index an uploaded PDF document."""
    filename = file.filename or ""
    if filename and not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FILE", "message": "Only PDF files are allowed."},
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > PDF_MAX_BYTES:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FILE", "message": "File exceeds maximum 20 MB limit."},
        )

    try:
        result = await get_rag_pipeline().aindex_pdf(raw_bytes, filename=filename or None)
    except DocumentLoadError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": exc.message},
        ) from exc

    return {
        "document_id": result.document_id,
        "filename": result.filename,
        "status": result.status,
        "page_count": result.page_count,
        "chunk_count": result.chunk_count,
        "embedding_model": result.embedding_model,
    }


@router.post("/rag/query")
async def rag_query(body: RagQueryRequest) -> dict[str, Any]:
    """Answer a question grounded in a specific indexed document_id."""
    try:
        result = await get_qa_service().answer_question(
            question=body.question,
            document_id=body.document_id,
            top_k=body.top_k,
        )
    except LLMError as exc:
        _raise_for_llm_error(exc)

    return {
        "document_id": result.document_id,
        "question": result.question,
        "evidence_status": result.evidence_status,
        "direct_answer": result.direct_answer,
        "explanation": result.explanation,
        "confidence": result.confidence,
        "best_score": result.best_score,
        "pages": list(result.pages),
        "citations": [
            {
                "chunk_id": c.chunk_id,
                "page_start": c.page_start,
                "page_end": c.page_end,
                "score": c.score,
                "excerpt": c.excerpt,
            }
            for c in result.citations
        ],
        "llm_called": result.llm_called,
        "model": result.model,
        "provider": result.provider,
        "prompt_version": result.prompt_version,
        "cached": result.cached,
        "used_fallback": result.used_fallback,
        "fallback_reason": result.fallback_reason,
    }


@router.delete("/rag/documents/{document_id}")
async def rag_delete_document(document_id: str) -> dict[str, Any]:
    """Delete all indexed vectors for document_id."""
    result = await get_rag_pipeline().adelete_document(document_id)
    return {
        "document_id": result.document_id,
        "deleted_vectors": result.deleted_vectors,
        "deleted": result.deleted,
    }
