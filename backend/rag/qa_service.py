"""End-to-end grounded RAG question-answering orchestrator."""

from __future__ import annotations

from dataclasses import dataclass

try:
    from backend.ai.generation_service import GenerationService
    from backend.config import RAG_TOP_K
    from backend.rag.citation_service import Citation, build_citations, cited_pages
    from backend.rag.rag_pipeline import RagPipeline
except ImportError:
    from ai.generation_service import GenerationService
    from config import RAG_TOP_K
    from rag.citation_service import Citation, build_citations, cited_pages
    from rag.rag_pipeline import RagPipeline


@dataclass(frozen=True)
class RagQaResult:
    """Complete grounded QA response with evidence status and metadata-only citations."""

    document_id: str
    question: str
    evidence_status: str
    direct_answer: str
    explanation: str
    confidence: str
    best_score: float
    citations: tuple[Citation, ...]
    pages: tuple[int, ...]
    llm_called: bool
    model: str | None = None
    provider: str | None = None
    prompt_version: str | None = None
    cached: bool = False
    used_fallback: bool = False
    fallback_reason: str | None = None


class RagQaService:
    """Coordinates retrieval threshold gating, grounded generation, and page citations."""

    def __init__(
        self,
        rag_pipeline: RagPipeline,
        generation_service: GenerationService,
    ) -> None:
        self.rag_pipeline = rag_pipeline
        self.generation_service = generation_service

    async def answer_question(
        self,
        *,
        question: str,
        document_id: str,
        top_k: int = RAG_TOP_K,
    ) -> RagQaResult:
        """Retrieve relevant chunks, gate on MIN_RELEVANCE_SCORE, generate, and cite."""
        retrieval = await self.rag_pipeline.aretrieve_context(
            question,
            document_id,
            top_k=top_k,
        )
        if retrieval.status == "insufficient_evidence" or retrieval.context is None:
            return RagQaResult(
                document_id=document_id,
                question=question,
                evidence_status="insufficient_evidence",
                direct_answer="Insufficient evidence in the indexed document to answer this question.",
                explanation="No retrieved passage met the minimum relevance threshold.",
                confidence="low",
                best_score=retrieval.best_score,
                citations=(),
                pages=(),
                llm_called=False,
            )

        gen = await self.generation_service.generate_grounded_answer(
            question=question,
            context=retrieval.context.context_text,
            allowed_chunk_ids=retrieval.context.included_chunk_ids,
        )
        citations = tuple(
            build_citations(
                gen.answer.supporting_chunk_ids,
                retrieval.context.chunks_by_id,
            )
        )
        pages = tuple(cited_pages(citations))

        return RagQaResult(
            document_id=document_id,
            question=question,
            evidence_status=gen.evidence_status,
            direct_answer=gen.answer.direct_answer,
            explanation=gen.answer.explanation,
            confidence=gen.answer.confidence,
            best_score=retrieval.best_score,
            citations=citations,
            pages=pages,
            llm_called=True,
            model=gen.model,
            provider=gen.provider,
            prompt_version=gen.prompt_version,
            cached=gen.cached,
            used_fallback=gen.used_fallback,
            fallback_reason=gen.fallback_reason,
        )
