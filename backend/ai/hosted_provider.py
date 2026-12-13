"""Hosted Gemini and OpenRouter providers with optional failover."""

from __future__ import annotations

from dataclasses import replace
from urllib.parse import quote

import httpx

try:
    from backend.ai.llm_client import (
        GenerationTimeout,
        InvalidModelOutput,
        LLMChatRequest,
        LLMChatResponse,
        LLMError,
        LLMHealthStatus,
        LLMProvider,
        ProviderUnavailable,
    )
except ImportError:
    from ai.llm_client import (
        GenerationTimeout,
        InvalidModelOutput,
        LLMChatRequest,
        LLMChatResponse,
        LLMError,
        LLMHealthStatus,
        LLMProvider,
        ProviderUnavailable,
    )


class GeminiProvider:
    """Google Gemini generateContent client using a header-only API key."""

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str,
        base_url: str = "https://generativelanguage.googleapis.com",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.model_name = model_name.strip()
        self.base_url = base_url.rstrip("/")
        self.transport = transport

    def _client(self, timeout_s: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout_s),
            transport=self.transport,
            trust_env=False,
        )

    async def chat(self, request: LLMChatRequest) -> LLMChatResponse:
        model = request.model.strip() or self.model_name
        if not self.api_key or not model:
            raise LLMError(
                "Gemini requires GEMINI_API_KEY and GEMINI_MODEL.",
                code="PROVIDER_NOT_CONFIGURED",
            )

        payload: dict[str, object] = {
            "systemInstruction": {"parts": [{"text": request.system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": request.user_prompt}]}],
            "generationConfig": {
                "temperature": request.temperature,
                "responseMimeType": "application/json",
            },
        }
        path = f"/v1beta/models/{quote(model, safe='')}:generateContent"
        try:
            async with self._client(request.timeout_s) as client:
                response = await client.post(
                    path,
                    headers={"x-goog-api-key": self.api_key},
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise GenerationTimeout("Gemini generation timed out.") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailable("Gemini request could not be completed.") from exc

        _raise_for_provider_status(response, "Gemini")
        try:
            result = response.json()
        except ValueError as exc:
            raise InvalidModelOutput("Gemini returned invalid JSON.") from exc

        candidates = result.get("candidates") if isinstance(result, dict) else None
        candidate = candidates[0] if isinstance(candidates, list) and candidates else None
        content = candidate.get("content") if isinstance(candidate, dict) else None
        parts = content.get("parts") if isinstance(content, dict) else None
        text = "".join(
            part["text"]
            for part in (parts if isinstance(parts, list) else [])
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
        if not text.strip():
            raise InvalidModelOutput("Gemini returned empty message content.")
        return LLMChatResponse(raw_text=text, model=model, provider=self.provider_name)

    async def health(self) -> LLMHealthStatus:
        if not self.api_key or not self.model_name:
            return LLMHealthStatus(
                server_reachable=False,
                model_available=False,
                model_name=self.model_name,
                detail="GEMINI_API_KEY and GEMINI_MODEL must both be configured.",
            )
        path = f"/v1beta/models/{quote(self.model_name, safe='')}"
        try:
            async with self._client(10.0) as client:
                response = await client.get(
                    path,
                    headers={"x-goog-api-key": self.api_key},
                )
        except httpx.HTTPError:
            return LLMHealthStatus(
                server_reachable=False,
                model_available=False,
                model_name=self.model_name,
                detail="Gemini could not be reached.",
            )
        return LLMHealthStatus(
            server_reachable=response.status_code < 500,
            model_available=response.is_success,
            model_name=self.model_name,
            available_models=[self.model_name] if response.is_success else [],
            detail=None if response.is_success else "Gemini rejected the configured model.",
        )


class OpenRouterProvider:
    """OpenRouter chat completions client using a header-only API key."""

    provider_name = "openrouter"

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str,
        base_url: str = "https://openrouter.ai",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.model_name = model_name.strip()
        self.base_url = base_url.rstrip("/")
        self.transport = transport

    def _client(self, timeout_s: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout_s),
            transport=self.transport,
            trust_env=False,
        )

    async def chat(self, request: LLMChatRequest) -> LLMChatResponse:
        model = request.model.strip() or self.model_name
        if not self.api_key or not model:
            raise LLMError(
                "OpenRouter requires OPENROUTER_API_KEY and OPENROUTER_MODEL.",
                code="PROVIDER_NOT_CONFIGURED",
            )

        payload: dict[str, object] = {
            "model": model,
            "temperature": request.temperature,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
        }
        if request.json_schema is not None:
            payload["response_format"] = {"type": "json_object"}

        try:
            async with self._client(request.timeout_s) as client:
                response = await client.post(
                    "/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise GenerationTimeout("OpenRouter generation timed out.") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailable("OpenRouter request could not be completed.") from exc

        _raise_for_provider_status(response, "OpenRouter")
        try:
            result = response.json()
        except ValueError as exc:
            raise InvalidModelOutput("OpenRouter returned invalid JSON.") from exc

        choices = result.get("choices") if isinstance(result, dict) else None
        choice = choices[0] if isinstance(choices, list) and choices else None
        message = choice.get("message") if isinstance(choice, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise InvalidModelOutput("OpenRouter returned empty message content.")
        return LLMChatResponse(raw_text=content, model=model, provider=self.provider_name)

    async def health(self) -> LLMHealthStatus:
        if not self.api_key or not self.model_name:
            return LLMHealthStatus(
                server_reachable=False,
                model_available=False,
                model_name=self.model_name,
                detail="OPENROUTER_API_KEY and OPENROUTER_MODEL must both be configured.",
            )
        try:
            async with self._client(10.0) as client:
                response = await client.get(
                    "/api/v1/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
        except httpx.HTTPError:
            return LLMHealthStatus(
                server_reachable=False,
                model_available=False,
                model_name=self.model_name,
                detail="OpenRouter could not be reached.",
            )

        if not response.is_success:
            return LLMHealthStatus(
                server_reachable=response.status_code < 500,
                model_available=False,
                model_name=self.model_name,
                detail="OpenRouter rejected the configured credentials.",
            )
        try:
            payload = response.json()
            models = payload.get("data", []) if isinstance(payload, dict) else []
        except (ValueError, AttributeError):
            models = []
        available = any(
            isinstance(model, dict) and model.get("id") == self.model_name
            for model in models
        )
        return LLMHealthStatus(
            server_reachable=True,
            model_available=available,
            model_name=self.model_name,
            available_models=[self.model_name] if available else [],
            detail=None if available else "Configured model is not listed by OpenRouter.",
        )


class FallbackProvider:
    """Try configured providers in order without exposing provider credentials."""

    def __init__(self, providers: list[tuple[LLMProvider, str]]) -> None:
        if not providers:
            raise ValueError("At least one provider is required.")
        self.providers = providers

    async def chat(self, request: LLMChatRequest) -> LLMChatResponse:
        last_error: LLMError | None = None
        for index, (provider, model_name) in enumerate(self.providers):
            try:
                response = await provider.chat(replace(request, model=model_name))
            except LLMError as exc:
                last_error = exc
                continue
            if index:
                return replace(
                    response,
                    used_fallback=True,
                    fallback_reason=last_error.code if last_error else "PRIMARY_FAILED",
                )
            return response
        if last_error is None:
            raise ProviderUnavailable()
        raise last_error

    async def health(self) -> LLMHealthStatus:
        last_status: LLMHealthStatus | None = None
        for provider, _model_name in self.providers:
            status = await provider.health()
            if status.server_reachable and status.model_available:
                return status
            last_status = status
        if last_status is None:
            return LLMHealthStatus(
                server_reachable=False,
                model_available=False,
                model_name="",
                detail="No AI providers are configured.",
            )
        return last_status

def _raise_for_provider_status(response: httpx.Response, provider: str) -> None:
    if response.status_code in (401, 403):
        raise LLMError(
            f"{provider} rejected its configured credentials.",
            code="PROVIDER_AUTH_FAILED",
        )
    if response.status_code == 429 or response.status_code >= 500:
        raise ProviderUnavailable(f"{provider} returned HTTP {response.status_code}.")
    if response.status_code >= 400:
        raise LLMError(
            f"{provider} rejected the generation request (HTTP {response.status_code}).",
            code="PROVIDER_REQUEST_FAILED",
        )
