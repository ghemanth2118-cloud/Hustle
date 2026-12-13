"""PDF text normalization and cleanup utilities."""

from __future__ import annotations

import re
import unicodedata

try:
    from backend.rag.document_loader import LoadedDocument, LoadedPage
except ImportError:
    from rag.document_loader import LoadedDocument, LoadedPage

_HYPHEN_BREAK_RE = re.compile(r"([A-Za-z])-\n([a-z])")
_INLINE_WS_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Normalize PDF text while preserving paragraph structure and readable punctuation."""
    if not text:
        return ""

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n").replace("\u00ad", "")

    # Strip non-printable control/format characters except newline and tab
    filtered = "".join(
        ch
        for ch in normalized
        if ch in ("\n", "\t") or unicodedata.category(ch) not in ("Cc", "Cf")
    )

    # Rejoin words hyphenated across PDF line breaks
    joined = _HYPHEN_BREAK_RE.sub(r"\1\2", filtered)

    lines = [_INLINE_WS_RE.sub(" ", line).strip() for line in joined.split("\n")]
    collapsed = _MULTI_NEWLINE_RE.sub("\n\n", "\n".join(lines))
    return collapsed.strip()


def clean_document(doc: LoadedDocument) -> LoadedDocument:
    """Clean every page of a LoadedDocument while preserving page numbers and metadata."""
    cleaned_pages = tuple(
        LoadedPage(page_number=page.page_number, text=clean_text(page.text))
        for page in doc.pages
    )
    return LoadedDocument(
        document_id=doc.document_id,
        filename=doc.filename,
        page_count=doc.page_count,
        pages=cleaned_pages,
    )
