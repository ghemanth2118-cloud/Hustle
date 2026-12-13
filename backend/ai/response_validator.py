"""JSON parsing, schema validation, and retrieved-chunk citation enforcement."""

from __future__ import annotations

import json
from collections.abc import Iterable

from pydantic import ValidationError

try:
    from backend.ai.llm_client import InvalidModelOutput
    from backend.ai.output_schemas import (
        ConceptExtractionOutput,
        GroundedAnswerOutput,
        QuestionGenerationOutput,
    )
except ImportError:
    from ai.llm_client import InvalidModelOutput
    from ai.output_schemas import (
        ConceptExtractionOutput,
        GroundedAnswerOutput,
        QuestionGenerationOutput,
    )


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip().startswith("```"):
            return "\n".join(lines[1:-1]).strip()
    return text


def validate_grounded_response(
    raw_text: str,
    allowed_chunk_ids: Iterable[str],
) -> GroundedAnswerOutput:
    """Parse and validate LLM JSON output, rejecting any unretrieved chunk_id."""
    cleaned = _strip_json_fences(raw_text)
    if not cleaned:
        raise InvalidModelOutput("Model returned empty output.")

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise InvalidModelOutput(f"Model returned invalid JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise InvalidModelOutput("Model JSON output must be an object.")

    try:
        parsed = GroundedAnswerOutput.model_validate(payload)
    except ValidationError as exc:
        raise InvalidModelOutput(f"Model JSON failed schema validation: {exc}") from exc

    allowed = {cid.strip() for cid in allowed_chunk_ids if cid and cid.strip()}
    deduped: list[str] = []
    seen: set[str] = set()
    for cid in parsed.supporting_chunk_ids:
        if cid not in allowed:
            raise InvalidModelOutput(
                f"Model cited chunk_id {cid!r} which is not in the retrieved chunk set."
            )
        if cid not in seen:
            seen.add(cid)
            deduped.append(cid)

    return parsed.model_copy(update={"supporting_chunk_ids": deduped})


def derive_evidence_status(output: GroundedAnswerOutput) -> str:
    """Map validated LLM output to 'supported', 'partially_supported', or 'insufficient_evidence'."""
    if not output.supporting_chunk_ids:
        return "insufficient_evidence"
    if output.confidence == "high":
        return "supported"
    return "partially_supported"


def _parse_json_object(raw_text: str) -> dict[str, object]:
    cleaned = _strip_json_fences(raw_text)
    if not cleaned:
        raise InvalidModelOutput("Model returned empty output.")
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise InvalidModelOutput(f"Model returned invalid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise InvalidModelOutput("Model JSON output must be an object.")
    return payload


def validate_concept_extraction_response(
    raw_text: str,
    page_count: int,
) -> ConceptExtractionOutput:
    """Parse and validate extracted concepts and prerequisite references."""
    payload = _parse_json_object(raw_text)
    try:
        parsed = ConceptExtractionOutput.model_validate(payload)
    except ValidationError as exc:
        raise InvalidModelOutput(f"Concept extraction JSON failed validation: {exc}") from exc

    seen_names: set[str] = set()
    unique_concepts = []
    for item in parsed.concepts:
        key = item.name.lower()
        if key in seen_names:
            raise InvalidModelOutput(f"Duplicate concept name: {item.name!r}")
        seen_names.add(key)
        page = (
            item.source_page
            if item.source_page is not None and 1 <= item.source_page <= page_count
            else None
        )
        unique_concepts.append(item.model_copy(update={"source_page": page}))

    name_by_lower = {c.name.lower(): c.name for c in unique_concepts}
    normalized = []
    for item in unique_concepts:
        valid_prereqs: list[str] = []
        seen_prereqs: set[str] = set()
        for p in item.prerequisites:
            p_lower = p.lower()
            if p_lower == item.name.lower() or p_lower not in name_by_lower or p_lower in seen_prereqs:
                continue
            seen_prereqs.add(p_lower)
            valid_prereqs.append(name_by_lower[p_lower])
        normalized.append(item.model_copy(update={"prerequisites": valid_prereqs}))

    return ConceptExtractionOutput(concepts=normalized)


def validate_question_generation_response(raw_text: str) -> QuestionGenerationOutput:
    """Parse and validate 3 generated MCQs across difficulties {1, 2, 3}."""
    payload = _parse_json_object(raw_text)
    try:
        parsed = QuestionGenerationOutput.model_validate(payload)
    except ValidationError as exc:
        raise InvalidModelOutput(f"Question generation JSON failed validation: {exc}") from exc

    difficulties = {q.difficulty for q in parsed.questions}
    if difficulties != {1, 2, 3}:
        raise InvalidModelOutput(
            f"Expected one question each for difficulties {{1, 2, 3}}, got {sorted(difficulties)}."
        )

    cleaned_questions = []
    for q in parsed.questions:
        cleaned_misc: dict[str, str] = {}
        for idx in range(4):
            if idx == q.correct_idx:
                continue
            text = str(q.misconceptions.get(str(idx), "")).strip()
            cleaned_misc[str(idx)] = text or "Review this concept and its prerequisites before retrying."
        cleaned_questions.append(q.model_copy(update={"misconceptions": cleaned_misc}))

    return QuestionGenerationOutput(questions=cleaned_questions)
