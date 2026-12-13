"""Pure mastery calculation, status classification, and readiness estimation logic."""

from __future__ import annotations

import math
from collections.abc import Sequence
from decimal import Decimal, ROUND_HALF_UP

try:
    from backend.config import (
        DIFFICULTY_TARGET,
        GREEN_MIN,
        GUESS_FLOOR,
        K,
        LOGISTIC_SCALE,
        RED_MAX,
    )
except ImportError:
    from config import (
        DIFFICULTY_TARGET,
        GREEN_MIN,
        GUESS_FLOOR,
        K,
        LOGISTIC_SCALE,
        RED_MAX,
    )


def update_mastery(m: float, difficulty: int, is_correct: bool) -> float:
    """Compute updated mastery score clamped to [0, 1] per doc 06 section 2."""
    if difficulty not in DIFFICULTY_TARGET:
        raise ValueError(f"Unsupported difficulty {difficulty!r}; expected one of {sorted(DIFFICULTY_TARGET)}.")
    target = DIFFICULTY_TARGET[difficulty]
    sigma = 1.0 / (1.0 + math.exp(-LOGISTIC_SCALE * (m - target)))
    p_correct = GUESS_FLOOR + (1.0 - GUESS_FLOOR) * sigma
    actual = 1.0 if is_correct else 0.0
    m_new = m + K * (actual - p_correct)
    return max(0.0, min(1.0, m_new))


def status(score: float, attempts_count: int) -> str:
    """Return display status ('untested', 'red', 'yellow', 'green') for a concept."""
    if attempts_count <= 0:
        return "untested"
    if score < RED_MAX:
        return "red"
    if score < GREEN_MIN:
        return "yellow"
    return "green"


def readiness(items: Sequence[tuple[float, int, float]]) -> dict[str, int]:
    """Compute weighted readiness estimate (0-100, HALF-UP) and coverage counts.

    Each item is (score, attempts_count, weight). Untested concepts count as 0.
    """
    total = len(items)
    if total == 0:
        return {"value": 0, "tested": 0, "total": 0}

    weighted_sum = Decimal("0")
    total_weight = Decimal("0")
    tested = 0

    for score, attempts_count, weight in items:
        w = Decimal(str(weight))
        total_weight += w
        if attempts_count > 0:
            tested += 1
            weighted_sum += w * Decimal(str(score))

    if total_weight <= 0:
        return {"value": 0, "tested": tested, "total": total}

    pct = (Decimal("100") * weighted_sum) / total_weight
    rounded = int(pct.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return {"value": rounded, "tested": tested, "total": total}


def apply_attempt(
    score: float,
    attempts_count: int,
    correct_streak: int,
    difficulty: int,
    is_correct: bool,
) -> tuple[float, int, int]:
    """Return (new_score, new_attempts_count, new_correct_streak) after an attempt."""
    new_score = update_mastery(score, difficulty, is_correct)
    new_attempts = attempts_count + 1
    new_streak = correct_streak + 1 if is_correct else 0
    return new_score, new_attempts, new_streak
