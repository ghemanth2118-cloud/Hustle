# RAG Architecture

## Overview
The Hustle RAG subsystem (`backend/rag/`) provides deterministic, document-isolated semantic retrieval over uploaded PDFs using PyMuPDF, local ONNX embeddings (`all-MiniLM-L6-v2`), and ChromaDB (`PersistentClient`, cosine distance).

## Module Pipeline
1. **`document_loader.py`**: Extracts page-by-page text via `pymupdf`, computes `document_id = sha256(file_bytes)`, and raises typed errors (`InvalidDocumentError`, `CorruptPdfError`, `EmptyOrScannedPdfError`) for non-PDFs, oversized files (`> 20 MB`), corrupt PDFs, or scanned/empty PDFs.
2. **`text_cleaner.py`**: Normalizes Unicode (`NFKC`), strips control characters (`Cc`/`Cf` except `\n`, `\t`), rejoins hyphenated line breaks, and preserves 1-indexed page numbers.
3. **`chunker.py`**: Splits each page independently into ~300–500 token overlapping chunks (`RAG_CHUNK_SIZE_TOKENS = 400`, `RAG_CHUNK_OVERLAP_TOKENS = 50`) so chunks never silently cross page boundaries. Each chunk carries `chunk_id`, `document_id`, `page_start`, `page_end`, `chunk_index`, and `token_count`.
4. **`embedding_service.py`**: Thread-safe singleton (`get_embedding_service`) loading `all-MiniLM-L6-v2` (384-d) via `ONNXMiniLM_L6_V2` (`onnxruntime` + `tokenizers`), with `asyncio.to_thread` async wrappers (`aembed_texts`, `aembed_query`).
5. **`vector_store.py`**: `ChromaVectorStore` using `chromadb.PersistentClient` with `hnsw:space = "cosine"`. Stores `embedding_model` in collection metadata and raises `EmbeddingModelMismatchError` if opened with a different model. Enforces `where={"document_id": document_id}` on all queries, treats duplicate `document_id` indexing as a no-op (`"already_indexed"`), and removes all vectors on `delete_document`.
6. **`retriever.py`**: `SemanticRetriever` implementing `Retriever` (with `SparseRetriever` and `Reranker` protocols reserved for future hybrid search/reranking). Gates results on `MIN_RELEVANCE_SCORE` (`0.25`), returning `status="insufficient_evidence"` when no chunk meets the threshold.
7. **`context_builder.py`**: Wraps retrieved chunks in `<untrusted_document_context>` and `<chunk id="...">` tags, omitting page numbers from LLM-facing text.
8. **`citation_service.py`**: Validates `supporting_chunk_ids` against retrieved chunks (`InvalidCitationError` on unknown IDs) and maps them strictly from chunk metadata to `page_start`/`page_end`.
9. **`rag_pipeline.py` & `qa_service.py`**: Orchestrates indexing, retrieval, threshold gating (skipping the LLM on `insufficient_evidence`), grounded generation, and citation assembly.
