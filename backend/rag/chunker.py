"""Page-aware text chunker producing token-bounded overlapping chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass

try:
    from backend.config import RAG_CHUNK_OVERLAP_TOKENS, RAG_CHUNK_SIZE_TOKENS
    from backend.rag.document_loader import LoadedDocument
except ImportError:
    from config import RAG_CHUNK_OVERLAP_TOKENS, RAG_CHUNK_SIZE_TOKENS
    from rag.document_loader import LoadedDocument

_TOKEN_RE = re.compile(r"\w+|[^\w\s]")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class DocumentChunk:
    """Single text chunk with provenance metadata."""

    chunk_id: str
    document_id: str
    text: str
    page_start: int
    page_end: int
    chunk_index: int
    token_count: int


def count_tokens(text: str) -> int:
    """Count word and punctuation tokens deterministically."""
    if not text:
        return 0
    return len(_TOKEN_RE.findall(text))


def _split_into_units(text: str, max_tokens: int) -> list[str]:
    """Split text into paragraph/sentence units, slicing oversized sentences by words."""
    units: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        para = paragraph.strip()
        if not para:
            continue
        if count_tokens(para) <= max_tokens:
            units.append(para)
            continue

        for sentence in _SENTENCE_SPLIT_RE.split(para):
            sent = sentence.strip()
            if not sent:
                continue
            if count_tokens(sent) <= max_tokens:
                units.append(sent)
                continue

            # Split an overly long sentence on whitespace boundaries
            words = sent.split()
            buf: list[str] = []
            for word in words:
                candidate = " ".join([*buf, word])
                if buf and count_tokens(candidate) > max_tokens:
                    units.append(" ".join(buf))
                    buf = [word]
                else:
                    buf.append(word)
            if buf:
                units.append(" ".join(buf))
    return units


def _trailing_overlap_text(text: str, overlap_tokens: int) -> str:
    """Extract up to overlap_tokens from the tail of text on word boundaries."""
    if overlap_tokens <= 0 or not text:
        return ""
    words = text.split()
    selected: list[str] = []
    for word in reversed(words):
        candidate = " ".join([word, *selected])
        if selected and count_tokens(candidate) > overlap_tokens:
            break
        selected.insert(0, word)
        if count_tokens(candidate) >= overlap_tokens:
            break
    return " ".join(selected)


def _chunk_page_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split a single page's cleaned text into overlapping token-bounded chunks."""
    units = _split_into_units(text, chunk_size)
    if not units:
        return []

    chunks: list[str] = []
    current_units: list[str] = []

    for unit in units:
        candidate = "\n\n".join([*current_units, unit]) if current_units else unit
        if current_units and count_tokens(candidate) > chunk_size:
            chunk_text = "\n\n".join(current_units).strip()
            chunks.append(chunk_text)
            overlap = _trailing_overlap_text(chunk_text, chunk_overlap)
            if overlap and count_tokens(f"{overlap} {unit}") <= chunk_size:
                current_units = [overlap, unit]
            else:
                current_units = [unit]
        else:
            current_units.append(unit)

    if current_units:
        chunks.append("\n\n".join(current_units).strip())

    return chunks


def chunk_document(
    doc: LoadedDocument,
    *,
    chunk_size: int = RAG_CHUNK_SIZE_TOKENS,
    chunk_overlap: int = RAG_CHUNK_OVERLAP_TOKENS,
) -> list[DocumentChunk]:
    """Chunk a LoadedDocument into page-bounded overlapping DocumentChunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must satisfy 0 <= chunk_overlap < chunk_size.")

    chunks: list[DocumentChunk] = []
    chunk_index = 0

    for page in doc.pages:
        page_text = page.text.strip()
        if not page_text:
            continue
        for chunk_text in _chunk_page_text(page_text, chunk_size, chunk_overlap):
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{doc.document_id}:{chunk_index}",
                    document_id=doc.document_id,
                    text=chunk_text,
                    page_start=page.page_number,
                    page_end=page.page_number,
                    chunk_index=chunk_index,
                    token_count=count_tokens(chunk_text),
                )
            )
            chunk_index += 1

    return chunks
