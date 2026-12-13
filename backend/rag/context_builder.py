"""Context formatter labeling retrieved chunks with chunk_ids inside untrusted delimiters."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

try:
    from backend.rag.chunker import count_tokens
    from backend.rag.retriever import RetrievedChunk
except ImportError:
    from rag.chunker import count_tokens
    from rag.retriever import RetrievedChunk


@dataclass(frozen=True)
class BuiltContext:
    """Formatted prompt context and lookup map of included chunks."""

    context_text: str
    included_chunk_ids: tuple[str, ...]
    chunks_by_id: dict[str, RetrievedChunk]
    total_tokens: int


def build_context(
    chunks: Sequence[RetrievedChunk],
    *,
    max_tokens: int | None = None,
) -> BuiltContext:
    """Format retrieved chunks with explicit chunk_id labels inside untrusted delimiters.

    Page numbers are intentionally omitted from the LLM-facing text so citations are
    derived exclusively from chunk metadata by citation_service.
    """
    if max_tokens is not None and max_tokens <= 0:
        raise ValueError("max_tokens must be positive when provided.")

    if not chunks:
        return BuiltContext(
            context_text="<untrusted_document_context>\n</untrusted_document_context>",
            included_chunk_ids=(),
            chunks_by_id={},
            total_tokens=0,
        )

    blocks: list[str] = []
    included_ids: list[str] = []
    chunks_by_id: dict[str, RetrievedChunk] = {}
    used_tokens = 0

    for chunk in chunks:
        chunk_tokens = count_tokens(chunk.text)
        if max_tokens is not None and included_ids and (used_tokens + chunk_tokens) > max_tokens:
            break
        block = f'<chunk id="{chunk.chunk_id}">\n{chunk.text}\n</chunk>'
        blocks.append(block)
        included_ids.append(chunk.chunk_id)
        chunks_by_id[chunk.chunk_id] = chunk
        used_tokens += chunk_tokens

    body = "\n\n".join(blocks)
    context_text = (
        "<untrusted_document_context>\n"
        f"{body}\n"
        "</untrusted_document_context>"
    )
    return BuiltContext(
        context_text=context_text,
        included_chunk_ids=tuple(included_ids),
        chunks_by_id=chunks_by_id,
        total_tokens=used_tokens,
    )
