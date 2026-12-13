"""Pydantic output schemas for structured LLM responses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class GroundedAnswerOutput(BaseModel):
    """Structured JSON output expected from the LLM for grounded RAG answers."""

    direct_answer: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    supporting_chunk_ids: list[str] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low"]

    @field_validator("direct_answer", "explanation")
    @classmethod
    def _must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("supporting_chunk_ids")
    @classmethod
    def _clean_chunk_ids(cls, values: list[str]) -> list[str]:
        return [v.strip() for v in values if isinstance(v, str) and v.strip()]


class ExtractedConceptItem(BaseModel):
    """Single concept and its direct prerequisites extracted from a study PDF."""

    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(..., min_length=1, max_length=400)
    source_page: int | None = None
    weight: int = Field(default=2, ge=1, le=3)
    prerequisites: list[str] = Field(default_factory=list)

    @field_validator("name", "description")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("prerequisites")
    @classmethod
    def _clean_prereqs(cls, values: list[str]) -> list[str]:
        return [v.strip() for v in values if isinstance(v, str) and v.strip()]


class ConceptExtractionOutput(BaseModel):
    """Structured JSON output for concept and prerequisite-edge extraction."""

    concepts: list[ExtractedConceptItem] = Field(..., min_length=3, max_length=15)


class GeneratedQuestionItem(BaseModel):
    """Single MCQ generated for a concept with misconception-mapped distractors."""

    difficulty: int = Field(..., ge=1, le=3)
    text: str = Field(..., min_length=15, max_length=400)
    options: list[str] = Field(..., min_length=4, max_length=4)
    correct_idx: int = Field(..., ge=0, le=3)
    misconceptions: dict[str, str] = Field(default_factory=dict)
    explanation: str = Field(..., min_length=1)

    @field_validator("text", "explanation")
    @classmethod
    def _non_blank_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("options")
    @classmethod
    def _validate_options(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip() for v in values]
        if len(cleaned) != 4 or any(not v for v in cleaned):
            raise ValueError("Exactly 4 non-empty options are required.")
        if len({v.lower() for v in cleaned}) != 4:
            raise ValueError("All 4 options must be distinct.")
        return cleaned


class QuestionGenerationOutput(BaseModel):
    """Structured JSON output for 3 MCQs (difficulties 1, 2, 3) per concept."""

    questions: list[GeneratedQuestionItem] = Field(..., min_length=3, max_length=3)
