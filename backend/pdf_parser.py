"""PDF text extraction and validation using PyMuPDF."""

from __future__ import annotations

import unicodedata

import pymupdf

try:
    from backend.config import PDF_MAX_BYTES, PDF_MIN_TEXT_CHARS
except ImportError:
    from config import PDF_MAX_BYTES, PDF_MIN_TEXT_CHARS


class InvalidPdfError(ValueError):
    """Raised when an uploaded file is not a valid, text-extractable PDF within limits."""

    def __init__(self, message: str, code: str = "INVALID_FILE") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


def _strip_control_chars(text: str) -> str:
    """Remove non-printable Unicode control characters while preserving newlines and tabs."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return "".join(
        ch
        for ch in normalized
        if ch in ("\n", "\t") or unicodedata.category(ch) != "Cc"
    )


def extract_pdf_text(file_bytes: bytes) -> tuple[str, int]:
    """Extract cleaned page-marked text and page count from PDF bytes.

    Raises InvalidPdfError if the payload is not a PDF, exceeds 20 MB, or yields
    fewer than 500 characters of extractable text.
    """
    if not isinstance(file_bytes, (bytes, bytearray)) or len(file_bytes) == 0:
        raise InvalidPdfError("Only PDF files are allowed.")

    raw = bytes(file_bytes)
    if len(raw) > PDF_MAX_BYTES:
        raise InvalidPdfError("File is too large (max 20 MB).")

    if b"%PDF-" not in raw[:1024]:
        raise InvalidPdfError("Only PDF files are allowed.")

    try:
        doc = pymupdf.open(stream=raw, filetype="pdf")
    except Exception as exc:
        raise InvalidPdfError("Only PDF files are allowed.") from exc

    try:
        page_count = doc.page_count
        if page_count <= 0:
            raise InvalidPdfError("No extractable text found.")

        page_chunks: list[str] = []
        raw_text_chars = 0
        for idx, page in enumerate(doc, start=1):
            cleaned = _strip_control_chars(page.get_text("text")).strip()
            raw_text_chars += len(cleaned)
            page_chunks.append(f"[Page {idx}]\n{cleaned}" if cleaned else f"[Page {idx}]")

        if raw_text_chars < PDF_MIN_TEXT_CHARS:
            raise InvalidPdfError("No extractable text found.")

        return "\n\n".join(page_chunks), page_count
    finally:
        doc.close()
