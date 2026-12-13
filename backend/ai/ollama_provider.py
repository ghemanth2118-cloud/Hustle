"""Async Ollama provider using httpx (/api/tags and /api/chat)."""

from __future__ import annotations

from typing import Any

import httpx

try:
    from backend.ai.llm_client import (
        GenerationTimeout,
        InvalidModelOutput,
        LLMChatRequest,
        LLMChatResponse,
        LLMHealthStatus,
        ModelNotPulled,
        OllamaUnavailable,
    )
    from backend.ai.model_registry import ModelInfo, ModelRegistry
    from backend.config import settings
except ImportError:
    from ai.llm_client import (
        GenerationTimeout,
        InvalidModelOutput,
        LLMChatRequest,
        LLMChatResponse,
        LLMHealthStatus,
        ModelNotPulled,
        OllamaUnavailable,
    )
    from ai.model_registry import ModelInfo, ModelRegistry
    from config import settings


class OllamaProvider:
    """Non-streaming Ollama HTTP client with first-call timeout and bounded retries."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        registry: ModelRegistry | None = None,
        first_call_timeout_s: float | None = None,
        timeout_s: float | None = None,
        max_retries: int | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.registry = registry or ModelRegistry()
        self.first_call_timeout_s = (
            settings.OLLAMA_FIRST_CALL_TIMEOUT_S
            if first_call_timeout_s is None
            else float(first_call_timeout_s)
        )
        self.timeout_s = settings.OLLAMA_TIMEOUT_S if timeout_s is None else float(timeout_s)
        self.max_retries = (
            settings.OLLAMA_MAX_RETRIES if max_retries is None else int(max_retries)
        )
        self._transport = transport
        self._warmed_up = False

    def _client(self, timeout_s: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout_s),
            transport=self._transport,
            trust_env=False,
        )

    async def list_models(self) -> list[ModelInfo]:
        """Fetch pulled models from Ollama GET /api/tags."""
        try:
            async with self._client(min(self.timeout_s, 10.0)) as client:
                resp = await client.get("/api/tags")
        except httpx.TimeoutException as exc:
            raise GenerationTimeout("Timed out querying Ollama /api/tags.") from exc
        except httpx.HTTPError as exc:
            raise OllamaUnavailable(f"Failed to reach Ollama at {self.base_url}.") from exc

        if resp.status_code >= 500:
            raise OllamaUnavailable(f"Ollama /api/tags returned HTTP {resp.status_code}.")
        if resp.status_code >= 400:
            raise OllamaUnavailable(f"Ollama /api/tags rejected request ({resp.status_code}).")

        try:
            payload = resp.json()
        except ValueError as exc:
            raise InvalidModelOutput("Ollama /api/tags returned invalid JSON.") from exc

        return ModelRegistry.parse_ollama_tags(payload)

    async def health(self) -> LLMHealthStatus:
        """Report server_reachable and model_available separately via /api/tags."""
        target_model = self.registry.primary_model
        try:
            models = await self.list_models()
        except Exception as exc:
            return LLMHealthStatus(
                server_reachable=False,
                model_available=False,
                model_name=target_model,
                available_models=[],
                detail=str(exc),
            )

        available_names = [m.name for m in models]
        model_available = self.registry.is_model_available(available_names, target_model)
        detail = None
        if not target_model:
            detail = "OLLAMA_MODEL is not configured."
        elif not model_available:
            detail = f"Model {target_model!r} is not pulled in Ollama."

        return LLMHealthStatus(
            server_reachable=True,
            model_available=model_available,
            model_name=target_model,
            available_models=available_names,
            detail=detail,
        )

    async def chat(self, request: LLMChatRequest) -> LLMChatResponse:
        """Send a non-streaming /api/chat request with Ollama JSON format constraint."""
        model = request.model.strip() or self.registry.primary_model
        if not model:
            raise ModelNotPulled("OLLAMA_MODEL is not configured.")

        effective_timeout = (
            max(request.timeout_s, self.first_call_timeout_s)
            if not self._warmed_up
            else (request.timeout_s or self.timeout_s)
        )

        body: dict[str, Any] = {
            "model": model,
            "stream": False,
            "options": {"temperature": request.temperature},
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
        }
        if request.json_schema is not None:
            body["format"] = request.json_schema

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with self._client(effective_timeout) as client:
                    resp = await client.post("/api/chat", json=body)
            except httpx.TimeoutException as exc:
                raise GenerationTimeout(
                    f"Ollama /api/chat timed out after {effective_timeout}s."
                ) from exc
            except httpx.HTTPError as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    continue
                raise OllamaUnavailable(
                    f"Failed to reach Ollama at {self.base_url} after {attempt + 1} attempts."
                ) from exc

            if resp.status_code == 404:
                raise ModelNotPulled(f"Model {model!r} is not pulled in Ollama.")
            if resp.status_code >= 500:
                last_exc = OllamaUnavailable(f"Ollama returned HTTP {resp.status_code}.")
                if attempt < self.max_retries:
                    continue
                raise last_exc
            if resp.status_code >= 400:
                raise InvalidModelOutput(f"Ollama rejected request with HTTP {resp.status_code}.")

            try:
                payload = resp.json()
            except ValueError as exc:
                raise InvalidModelOutput("Ollama /api/chat returned non-JSON HTTP body.") from exc

            message = payload.get("message") if isinstance(payload, dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            if not isinstance(content, str) or not content.strip():
                raise InvalidModelOutput("Ollama /api/chat returned empty message content.")

            self._warmed_up = True
            return LLMChatResponse(
                raw_text=content,
                model=str(payload.get("model") or model),
                provider="ollama",
            )

        raise OllamaUnavailable(f"Ollama request failed: {last_exc}")
