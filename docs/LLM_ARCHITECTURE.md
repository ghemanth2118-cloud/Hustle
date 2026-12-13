# LLM Architecture

## Overview
The Hustle AI subsystem (`backend/ai/`) provides structured, local-first LLM inference via Ollama (`/api/chat`, `stream=false`) with strict JSON schema enforcement, bounded retries, and deterministic caching.

## Modules
1. **`model_registry.py`**: Reads `OLLAMA_MODEL`, `AI_ALLOW_FALLBACK`, and `AI_FALLBACK_PROVIDER` from `Settings` (`backend/config.py`) with no hardcoded model names. Parses `/api/tags` into `ModelInfo` records.
2. **`llm_client.py`**: Defines `LLMProvider`, `LLMChatRequest`, `LLMChatResponse`, `LLMHealthStatus`, and typed errors: `OllamaUnavailable`, `ModelNotPulled`, `GenerationTimeout`, `InvalidModelOutput`.
3. **`ollama_provider.py`**: Async `httpx` client (`trust_env=False` for localhost) calling `/api/chat` with `stream=false`, low `temperature` (`0.1`), and JSON schema passed via Ollama's `format` parameter. Uses `OLLAMA_FIRST_CALL_TIMEOUT_S` (`120s`) before warmup and `OLLAMA_TIMEOUT_S` (`45s`) afterward. `health()` reports `server_reachable` and `model_available` separately via `/api/tags`.
4. **`prompt_manager.py`**: Loads versioned prompt templates from `backend/ai/prompts/*.txt`.
5. **`output_schemas.py`**: Pydantic v2 `GroundedAnswerOutput` (`direct_answer`, `explanation`, `supporting_chunk_ids`, `confidence`).
6. **`response_validator.py`**: Parses JSON, validates against `GroundedAnswerOutput`, rejects any `chunk_id` not in the retrieved set (`InvalidModelOutput`), and derives `evidence_status` (`"supported"`, `"partially_supported"`, `"insufficient_evidence"`).
7. **`cache.py`**: Thread-safe `AICache` keyed by `prompt_version + model_name + sha256(context + question)`.
8. **`generation_service.py`**: Coordinates prompt loading, cache lookup, Ollama calls, and up to `OLLAMA_MAX_RETRIES` (`2`) retries on `InvalidModelOutput`. Fallback providers remain disabled unless `AI_ALLOW_FALLBACK=true`.
