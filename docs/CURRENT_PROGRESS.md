# Current Progress

## Verified
- **Python 3.12 venv**: `backend\.venv\Scripts\python.exe --version` -> `Python 3.12.10`.
- **Full pytest suite (unit + API + adversarial + live Ollama)**: `backend\.venv\Scripts\python.exe -m pytest -v tests` -> `94 passed in 19.19s` (`0 failed, 0 skipped, 0 errors`).
- **Kinematics retrieval-only eval (15 questions)**: `backend\.venv\Scripts\python.exe backend\tests\eval\run_eval.py` -> Top-1/3/5 hit rate `12/12 (100.0%)`, unanswerable rejected `3/3 (100.0%)`.
- **5-question Kinematics RAG check**: `RagPipeline` indexed `backend/tests/eval/kinematics_chapter.pdf` (`pages=8, chunks=8`) and matched `5/5` expected pages at top-1.
- **Live FastAPI + Ollama (`qwen2.5:1.5b`) routes**: `GET /ai/health` (`200`), `GET /ai/models` (`200`), `POST /rag/index` (`200`), `POST /rag/query` (`200`), `DELETE /rag/documents/{id}` (`200`).

## Implemented but not verified
- `_SentenceTransformerBackend` in `backend/rag/embedding_service.py` (blocked on this Windows host by Application Control on `regex._regex` / `sklearn._isfinite`; `all-MiniLM-L6-v2` runs via `ONNXMiniLM_L6_V2` instead).

## Not done
- Quiz, document upload/graph, gap analysis, revision, and dashboard API endpoints (`T14`–`T17`).
- LLM concept & question extraction pipeline (`T11`–`T13`).
- Frontend integration (`VITE_USE_MOCK=false`) and deployment.
