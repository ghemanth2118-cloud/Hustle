"""Citation mapping from validated chunk_ids to exact chunk page metadata."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

try:
    from backend.rag.retriever import RetrievedChunk
except ImportError:
    from rag.retriever import RetrievedChunk


class InvalidCitationError(ValueError):
    """Raised when a cited chunk_id does not belong to the retrieved chunk set."""


@dataclass(frozen=True)
class Citation:
    """Grounded citation derived strictly from retrieved chunk metadata."""

    chunk_id: str
    document_id: str
    page_start: int
    page_end: int
    score: float
    excerpt: str


def _normalize_chunk_map(
    retrieved_chunks: Mapping[str, RetrievedChunk] | Sequence[RetrievedChunk],
) -> dict[str, RetrievedChunk]:
    if isinstance(retrieved_chunks, Mapping):
        return dict(retrieved_chunks)
    return {chunk.chunk_id: chunk for chunk in retrieved_chunks}


def _make_excerpt(text: str, max_chars: int = 180) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."


def build_citations(
    supporting_chunk_ids: Sequence[str],
    retrieved_chunks: Mapping[str, RetrievedChunk] | Sequence[RetrievedChunk],
    *,
    excerpt_max_chars: int = 180,
) -> list[Citation]:
    """Map validated chunk_ids to Citation objects using chunk metadata only.

    Raises InvalidCitationError if any chunk_id is not present in retrieved_chunks.
    """
    chunk_map = _normalize_chunk_map(retrieved_chunks)
    seen: set[str] = set()
    citations: list[Citation] = []

    for raw_id in supporting_chunk_ids:
        cid = raw_id.strip()
        if cid not in chunk_map:
            raise InvalidCitationError(
                f"Cited chunk_id {cid!r} was not in the retrieved chunk set."
            )
        if cid in seen:
            continue
        seen.add(cid)
        chunk = chunk_map[cid]
        citations.append(
            Citation(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                score=chunk.score,
                excerpt=_make_excerpt(chunk.text, max_chars=excerpt_max_chars),
            )
        )

    return citations


def cited_pages(citations: Sequence[Citation]) -> list[int]:
    """Return sorted unique 1-indexed page numbers covered by citations."""
    pages: set[int] = set()
    for citation in citations:
        for p in range(citation.page_start, citation.page_end + 1):
            pages.add(p)
    return sorted(pages)
