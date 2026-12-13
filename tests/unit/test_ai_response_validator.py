"""Unit tests for backend.ai.response_validator."""

from __future__ import annotations

import pytest

from backend.ai.llm_client import InvalidModelOutput
from backend.ai.response_validator import derive_evidence_status, validate_grounded_response


def test_validate_grounded_response_accepts_valid_json_and_deduplicates() -> None:
    """Valid JSON with retrieved chunk_ids passes and deduplicates supporting_chunk_ids."""
    raw = (
        '{"direct_answer":"Acceleration is -9.8 m/s^2.",'
        '"explanation":"Gravity acts downward throughout free fall.",'
        '"supporting_chunk_ids":["c1","c1"],'
        '"confidence":"high"}'
    )
    validated = validate_grounded_response(raw, allowed_chunk_ids=["c1", "c2"])
    assert validated.supporting_chunk_ids == ["c1"]
    assert derive_evidence_status(validated) == "supported"


def test_validate_grounded_response_rejects_bad_json_and_hallucinated_chunk_ids() -> None:
    """Rejects malformed JSON, missing fields, and any chunk_id not in retrieved set."""
    with pytest.raises(InvalidModelOutput):
        validate_grounded_response("not json", allowed_chunk_ids=["c1"])

    hallucinated = (
        '{"direct_answer":"Answer","explanation":"Why",'
        '"supporting_chunk_ids":["c1","fake_chunk"],"confidence":"medium"}'
    )
    with pytest.raises(InvalidModelOutput, match="not in the retrieved chunk set"):
        validate_grounded_response(hallucinated, allowed_chunk_ids=["c1", "c2"])
