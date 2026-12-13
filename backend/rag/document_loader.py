"""Page-aware PDF loading and validation using PyMuPDF."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pymupdf

try:
    from backend.config import PDF_MAX_BYTES
except ImportError:
    from config import PDF_MAX_BYTES


class DocumentLoadError(ValueError):
    """Base typed error for PDF loading failures."""

    def __init__(self, message: str, code: str = "INVALID_FILE") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class InvalidDocumentError(DocumentLoadError):
    """Raised when the input is empty, oversized, or not a PDF."""

    def __init__(self, message: str = "Only PDF files are allowed.") -> None:
        super().__init__(message, code="INVALID_FILE")


class CorruptPdfError(DocumentLoadError):
    """Raised when a PDF file cannot be parsed or is corrupted."""

    def __init__(self, message: str = "PDF file is corrupt or unreadable.") -> None:
        super().__init__(message, code="CORRUPT_PDF")


class EmptyOrScannedPdfError(DocumentLoadError):
    """Raised when a PDF has no extractable text (empty or scanned image-only)."""

    def __init__(
        self,
        message: str = "No extractable text found in PDF (empty or scanned document).",
    ) -> None:
        super().__init__(message, code="NO_EXTRACTABLE_TEXT")


@dataclass(frozen=True)
class LoadedPage:
    """Single extracted PDF page preserving its 1-indexed page number."""

    page_number: int
    text: str


@dataclass(frozen=True)
class LoadedDocument:
    """Extracted document payload keyed by SHA-256 of raw file bytes."""

    document_id: str
    filename: str | None
    page_count: int
    pages: tuple[LoadedPage, ...]


def compute_document_id(file_bytes: bytes) -> str:
    """Return deterministic SHA-256 hex digest of raw PDF bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def load_pdf(
    file_bytes: bytes,
    *,
    filename: str | None = None,
    max_bytes: int = PDF_MAX_BYTES,
    min_extractable_chars: int = 1,
) -> LoadedDocument:
    """Extract page-by-page text from PDF bytes using PyMuPDF.

    Raises:
        InvalidDocumentError: Empty payload, non-PDF bytes, or exceeds max_bytes.
        CorruptPdfError: Malformed/corrupted PDF that PyMuPDF cannot open or read.
        EmptyOrScannedPdfError: Valid PDF structure with no extractable text.
    """
    if not isinstance(file_bytes, (bytes, bytearray)) or len(file_bytes) == 0:
        raise InvalidDocumentError("Only PDF files are allowed.")

    raw = bytes(file_bytes)
    if len(raw) > max_bytes:
        raise InvalidDocumentError("File exceeds maximum allowed PDF size.")

    if b"%PDF-" not in raw[:1024]:
        raise InvalidDocumentError("Only PDF files are allowed.")

    document_id = compute_document_id(raw)

    try:
        doc = pymupdf.open(stream=raw, filetype="pdf")
    except Exception as exc:
        raise CorruptPdfError("PDF file is corrupt or unreadable.") from exc

    try:
        page_count = doc.page_count
        if page_count <= 0:
            raise CorruptPdfError("PDF file is corrupt or contains no pages.")

        pages: list[LoadedPage] = []
        total_non_ws_chars = 0
        try:
            for idx, page in enumerate(doc, start=1):
                page_text = page.get_text("text")
                total_non_ws_chars += len("".join(page_text.split()))
                pages.append(LoadedPage(page_number=idx, text=page_text))
        except Exception as exc:
            raise CorruptPdfError("PDF file is corrupt or unreadable.") from exc

        if total_non_ws_chars < min_extractable_chars:
            raise EmptyOrScannedPdfError()

        return LoadedDocument(
            document_id=document_id,
            filename=filename,
            page_count=page_count,
            pages=tuple(pages),
        )
    finally:
        doc.close()


def load_pdf_file(path: str | Path, *, max_bytes: int = PDF_MAX_BYTES) -> LoadedDocument:
    """Load and validate a PDF file from disk."""
    pdf_path = Path(path)
    return load_pdf(pdf_path.read_bytes(), filename=pdf_path.name, max_bytes=max_bytes)
