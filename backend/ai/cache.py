"""Deterministic response cache keyed by prompt_version, model, context, and question."""

from __future__ import annotations

import hashlib
import threading
from typing import Any


def build_cache_key(
    *,
    prompt_version: str,
    model_name: str,
    context: str,
    question: str,
) -> str:
    """Build deterministic cache key: prompt_version + model + sha256(context + question)."""
    payload_hash = hashlib.sha256(
        f"{context}\n---QUESTION---\n{question}".encode("utf-8")
    ).hexdigest()
    return f"{prompt_version}:{model_name}:{payload_hash}"


class AICache:
    """Thread-safe in-memory cache for validated LLM responses."""

    def __init__(self, max_entries: int = 256) -> None:
        self.max_entries = max(1, max_entries)
        self._lock = threading.Lock()
        self._store: dict[str, Any] = {}

    def get(self, key: str) -> Any | None:
        """Return cached value for key, or None if missing."""
        with self._lock:
            return self._store.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key, evicting oldest entry if at capacity."""
        with self._lock:
            if key not in self._store and len(self._store) >= self.max_entries:
                oldest_key = next(iter(self._store))
                del self._store[oldest_key]
            self._store[key] = value

    def clear(self) -> None:
        """Remove all cached entries."""
        with self._lock:
            self._store.clear()
