"""Unit tests for backend.ai.output_schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.ai.output_schemas import GroundedAnswerOutput


def test_grounded_answer_output_schema_and_validation() -> None:
    """Validates required fields, confidence enum, and generates JSON schema for Ollama."""
    parsed = GroundedAnswerOutput(
        direct_answer="Horizontal velocity remains constant.",
        explanation="Air resistance is neglected, so horizontal acceleration is zero.",
        supporting_chunk_ids=["doc1:1", " doc1:1 "],
        confidence="high",
    )
    assert parsed.supporting_chunk_ids == ["doc1:1", "doc1:1"]
    schema = GroundedAnswerOutput.model_json_schema()
    assert "properties" in schema
    assert set(schema["properties"].keys()) == {
        "direct_answer",
        "explanation",
        "supporting_chunk_ids",
        "confidence",
    }

    with pytest.raises(ValidationError):
        GroundedAnswerOutput(
            direct_answer="   ",
            explanation="ok",
            supporting_chunk_ids=[],
            confidence="high",
        )
    with pytest.raises(ValidationError):
        GroundedAnswerOutput(
            direct_answer="ok",
            explanation="ok",
            supporting_chunk_ids=[],
            confidence="certain",  # type: ignore[arg-type]
        )
