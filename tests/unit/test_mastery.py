"""Unit tests for mastery calculations, status thresholds, and readiness (T07)."""

from __future__ import annotations

import pytest

from backend.mastery import apply_attempt, readiness, status, update_mastery


@pytest.mark.parametrize(
    ("m", "difficulty", "is_correct", "expected"),
    [
        (0.50, 2, True, 0.6125),
        (0.50, 2, False, 0.3125),
        (0.32, 1, True, 0.428),
        (0.32, 1, False, 0.128),
        (0.50, 1, False, 0.2698),
    ],
)
def test_update_mastery_worked_examples(
    m: float, difficulty: int, is_correct: bool, expected: float
) -> None:
    """All 5 worked examples from doc 06 section 2 match within 0.001."""
    assert update_mastery(m, difficulty, is_correct) == pytest.approx(expected, abs=0.001)


def test_update_mastery_clamps_and_validates() -> None:
    """Mastery stays clamped within [0, 1] and rejects invalid difficulties."""
    assert 0.0 <= update_mastery(0.0, 1, False) <= 1.0
    assert update_mastery(0.0, 1, False) == 0.0
    assert update_mastery(0.99, 3, True) <= 1.0

    with pytest.raises(ValueError):
        update_mastery(0.5, 4, True)


def test_status_exact_boundaries() -> None:
    """Status handles untested, red (<0.4), yellow [0.4, 0.7), and green (>=0.7)."""
    assert status(0.9, 0) == "untested"
    assert status(0.1, 0) == "untested"
    assert status(0.399, 1) == "red"
    assert status(0.4, 1) == "yellow"
    assert status(0.699, 1) == "yellow"
    assert status(0.7, 1) == "green"


def test_readiness_example_and_half_up_rounding() -> None:
    """Readiness matches doc 06 sec 8 example and uses HALF-UP rounding."""
    # Example: (0.8, 0.6, 0.3, untested) -> 42.5 -> 43, tested 3 of 4
    items = [
        (0.8, 2, 1.0),
        (0.6, 1, 1.0),
        (0.3, 1, 1.0),
        (0.5, 0, 1.0),
    ]
    assert readiness(items) == {"value": 43, "tested": 3, "total": 4}

    # Additional HALF-UP rounding check (e.g. 0.5 / 2 = 25.0, 0.015 -> 1.5 -> 2)
    half_up_items = [
        (0.015, 1, 1.0),
    ]
    assert readiness(half_up_items) == {"value": 2, "tested": 1, "total": 1}

    # Weighted readiness check
    weighted = [
        (1.0, 1, 3.0),
        (0.0, 1, 1.0),
    ]
    assert readiness(weighted) == {"value": 75, "tested": 2, "total": 2}
    assert readiness([]) == {"value": 0, "tested": 0, "total": 0}


def test_apply_attempt_updates_score_attempts_and_streak() -> None:
    """apply_attempt increments attempts_count and updates correct_streak."""
    new_score, attempts, streak = apply_attempt(0.5, 0, 0, 2, True)
    assert new_score == pytest.approx(0.6125, abs=0.001)
    assert attempts == 1
    assert streak == 1

    new_score2, attempts2, streak2 = apply_attempt(new_score, attempts, streak, 2, False)
    assert attempts2 == 2
    assert streak2 == 0
    assert new_score2 < new_score
