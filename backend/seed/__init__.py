"""Pre-seeded offline demo dataset and loaders for Hustle."""

try:
    from backend.seed.loader import load_demo_document, populate_document_with_seed
except ImportError:
    from seed.loader import load_demo_document, populate_document_with_seed

__all__ = ["load_demo_document", "populate_document_with_seed"]
