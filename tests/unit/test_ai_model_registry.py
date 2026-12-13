"""Unit tests for backend.ai.model_registry."""

from __future__ import annotations

from backend.ai.model_registry import ModelRegistry


def test_model_registry_availability_and_fallback_disabled_by_default() -> None:
    """is_model_available checks exact/latest tags and fallback stays disabled by default."""
    reg = ModelRegistry(primary_model="qwen2.5:1.5b")
    assert reg.is_model_available(["qwen2.5:1.5b"]) is True
    assert reg.is_model_available(["llama3.2:3b"]) is False
    assert reg.is_model_available([]) is False
    assert reg.get_fallback_spec() is None

    untagged = ModelRegistry(primary_model="llama3.2")
    assert untagged.is_model_available(["llama3.2:latest"]) is True

    empty_cfg = ModelRegistry(primary_model="")
    assert empty_cfg.is_model_available(["qwen2.5:1.5b"]) is False


def test_parse_ollama_tags_and_explicit_fallback() -> None:
    """Parses /api/tags payload and exposes fallback only when explicitly enabled."""
    payload = {
        "models": [
            {
                "name": "qwen2.5:1.5b",
                "size": 986061892,
                "details": {
                    "family": "qwen2",
                    "parameter_size": "1.5B",
                    "quantization_level": "Q4_K_M",
                },
            }
        ]
    }
    parsed = ModelRegistry.parse_ollama_tags(payload)
    assert len(parsed) == 1
    assert parsed[0].name == "qwen2.5:1.5b"
    assert parsed[0].provider == "ollama"
    assert parsed[0].parameter_size == "1.5B"

    with_fb = ModelRegistry(
        primary_model="qwen2.5:1.5b",
        allow_fallback=True,
        fallback_provider="openrouter",
        fallback_model="google/gemini-2.0-flash",
    )
    assert with_fb.get_fallback_spec() == ("openrouter", "google/gemini-2.0-flash")
