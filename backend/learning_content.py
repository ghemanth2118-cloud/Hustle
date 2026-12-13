"""Detailed learning guide builder, diverse question generator, and deduplication helpers."""

from __future__ import annotations

import hashlib
import re
from typing import Any

DIFFICULTY_LEVELS: tuple[str, ...] = (
    "beginner",
    "easy",
    "intermediate",
    "advanced",
    "expert",
)

DIFFICULTY_TO_ELO: dict[str, int] = {
    "beginner": 1,
    "easy": 1,
    "intermediate": 2,
    "advanced": 3,
    "expert": 3,
}

_FORMULA_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*\s*=\s*[^.;,\n]{2,50})")
_NUMBER_FACT_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(m/s\^2|m/s|km/h|degrees?|m|s|kg|N|J|W|Hz|V|A|%)\b")


def normalize_text(text: str) -> str:
    """Normalize text for hashing and similarity comparison."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def question_content_hash(text: str, answer_key: str) -> str:
    """Compute a deterministic SHA-256 identity hash for a question and its answer."""
    payload = f"{normalize_text(text)}||{normalize_text(answer_key)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def token_similarity(a: str, b: str) -> float:
    """Compute Jaccard token similarity in [0, 1] for fast semantic near-duplicate detection."""
    ta = set(normalize_text(a).split())
    tb = set(normalize_text(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def is_duplicate_question(
    candidate_text: str,
    candidate_hash: str,
    existing_hashes: set[str],
    existing_texts: list[str],
    threshold: float = 0.84,
) -> bool:
    """Return True if candidate matches an existing hash or has high token similarity."""
    if candidate_hash in existing_hashes:
        return True
    for prev in existing_texts:
        if token_similarity(candidate_text, prev) >= threshold:
            return True
    return False


def _extract_formulas(sentences: list[str]) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    for sent in sentences:
        for m in _FORMULA_RE.finditer(sent):
            expr = m.group(1).strip()
            if expr.lower() in seen or len(expr) < 5:
                continue
            seen.add(expr.lower())
            found.append({"formula": expr, "meaning": sent})
            if len(found) >= 4:
                return found
    return found


def build_detailed_learning_guide(
    *,
    name: str,
    description: str,
    unit_name: str,
    source_page: int | None,
    source_sentences: list[str],
    prerequisites: list[str],
    related_concepts: list[str],
    formulas: list[dict[str, str]] | None = None,
    practice_prompts: list[str] | None = None,
) -> dict[str, Any]:
    """Build the 15-section structured learning guide distinguishing source material from AI notes."""
    page_label = f"Page {source_page}" if source_page else "Uploaded document"
    clean_sents = [s.strip() for s in source_sentences if s and s.strip()]
    primary_fact = clean_sents[0] if clean_sents else description
    secondary_fact = clean_sents[1] if len(clean_sents) > 1 else description
    third_fact = clean_sents[2] if len(clean_sents) > 2 else secondary_fact

    extracted_formulas = formulas if formulas is not None else _extract_formulas(clean_sents)
    if not extracted_formulas:
        extracted_formulas = [
            {
                "formula": f"Core relationship in {name}",
                "meaning": primary_fact,
            }
        ]

    prereq_list = prerequisites or ["Foundational chapter terminology"]
    related_list = related_concepts or [unit_name]
    step_by_step = [
        f"Step 1 (Identify): Recognize when a problem involves {name} ({page_label}).",
        f"Step 2 (Setup): Check prerequisites ({', '.join(prereq_list[:2])}) and list known quantities or conditions.",
        f"Step 3 (Apply): Use the core principle — {primary_fact}",
        f"Step 4 (Verify): Confirm units, signs, and physical/logical consistency against {secondary_fact}",
    ]

    return {
        "introduction": f"{name} is a core topic in {unit_name}. {description}",
        "detailed_explanation": " ".join(clean_sents[:4]) if clean_sents else description,
        "importance": (
            f"Mastering {name} is essential for {unit_name} because downstream concepts "
            f"({', '.join(related_list[:3])}) build directly on it."
        ),
        "prerequisites_summary": prereq_list,
        "step_by_step": step_by_step,
        "formulas": extracted_formulas,
        "real_world_applications": [
            f"Applying {name} to analyze real-world problems covered in {unit_name}.",
            f"Connecting {name} with {related_list[0]} in practical problem solving.",
        ],
        "practical_examples": [
            f"Source excerpt ({page_label}): {primary_fact}",
            f"Applied check: {third_fact}",
        ],
        "solved_examples": [
            {
                "problem": f"Given a scenario involving {name}, how do you apply its core principle?",
                "solution": f"Start from the {page_label} definition: {primary_fact} Then verify with {secondary_fact}",
            }
        ],
        "common_mistakes": [
            f"Skipping prerequisite checks ({', '.join(prereq_list[:2])}) before solving {name} problems.",
            f"Confusing {name} with {related_list[0]} or ignoring boundary/sign conditions.",
        ],
        "confused_concepts": [
            {
                "concept": related_list[0],
                "distinction": f"{name} focuses on '{description}', whereas {related_list[0]} addresses a distinct step in {unit_name}.",
            }
        ],
        "key_points": [
            primary_fact,
            secondary_fact,
            f"Source reference: {page_label} ({unit_name}).",
        ],
        "related_concepts": related_list,
        "practice_questions": practice_prompts or [
            f"State the core rule of {name} in your own words.",
            f"Explain how {name} connects to {related_list[0]}.",
        ],
        "revision_notes": [
            f"{name} ({page_label}): {description}",
            f"Remember: {primary_fact}",
        ],
        "source_excerpts": clean_sents[:4],
        "source_vs_ai_note": (
            f"Source material from {page_label} is preserved in the excerpts and formulas; "
            "study tips, step-by-step scaffolding, and common mistakes are structured learning aids."
        ),
    }


def _truncate(text: str, limit: int = 120) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def generate_diverse_concept_questions(
    *,
    concept_name: str,
    description: str,
    unit_name: str,
    source_page: int | None,
    source_sentences: list[str],
    other_concepts: list[dict[str, Any]],
    concept_idx: int,
) -> list[dict[str, Any]]:
    """Generate 8+ diverse, non-repetitive questions across all 5 difficulties and multiple formats."""
    sents = [s.strip() for s in source_sentences if s and s.strip()]
    fact1 = sents[0] if sents else description
    fact2 = sents[1] if len(sents) > 1 else fact1
    fact3 = sents[2] if len(sents) > 2 else fact2
    page_ref = f"page {source_page}" if source_page else "the uploaded PDF"

    other_facts = [
        o["description"]
        for o in other_concepts
        if o["name"] != concept_name and o.get("description")
    ]
    while len(other_facts) < 6:
        other_facts.append(f"A rule belonging to a separate topic outside {concept_name}.")

    other_names = [o["name"] for o in other_concepts if o["name"] != concept_name]
    while len(other_names) < 4:
        other_names.append(f"Topic {len(other_names) + 1}")

    generated: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    seen_texts: list[str] = []

    def _add(item: dict[str, Any], answer_key: str) -> None:
        h = question_content_hash(item["text"], answer_key)
        if is_duplicate_question(item["text"], h, seen_hashes, seen_texts):
            return
        seen_hashes.add(h)
        seen_texts.append(item["text"])
        item["content_hash"] = h
        item["unit_name"] = unit_name
        item["source_page"] = source_page
        generated.append(item)

    def _build_4_options(correct: str, wrongs: list[str], cidx: int) -> tuple[list[str], dict[str, str]]:
        unique_w: list[str] = []
        used = {correct.lower()}
        for w in wrongs:
            cand = _truncate(w, 115)
            if cand.lower() not in used:
                used.add(cand.lower())
                unique_w.append(cand)
        k = 1
        while len(unique_w) < 3:
            cand = f"Statement unrelated to {concept_name} ({k})"
            if cand.lower() not in used:
                used.add(cand.lower())
                unique_w.append(cand)
            k += 1
        opts: list[str] = []
        w_it = iter(unique_w[:3])
        for i in range(4):
            opts.append(_truncate(correct, 115) if i == cidx else next(w_it))
        misc = {
            str(i): f"Option {i + 1} describes a different concept rather than {concept_name}."
            for i in range(4)
            if i != cidx
        }
        return opts, misc

    # 1. Beginner — True/False
    tf_true = concept_idx % 2 == 0
    tf_text = (
        f"True or False ({page_ref}): {fact1}"
        if tf_true
        else f"True or False: {concept_name} is defined as '{_truncate(other_facts[0], 110)}'."
    )
    tf_cidx = 0 if tf_true else 1
    _add(
        {
            "difficulty": 1,
            "difficulty_label": "beginner",
            "question_type": "true_false",
            "text": tf_text,
            "options": ["True", "False", "Only in special cases", "Cannot be determined"],
            "correct_idx": tf_cidx,
            "explanation": f"From {page_ref}: {fact1}",
            "misconceptions": {
                str(i): f"Check the definition of {concept_name} on {page_ref}."
                for i in range(4)
                if i != tf_cidx
            },
            "answer_data": {"correct_bool": tf_true},
        },
        str(tf_true),
    )

    # 2. Easy — Standard MCQ
    cidx_mcq = (concept_idx + 1) % 4
    opts_mcq, misc_mcq = _build_4_options(description, other_facts[0:3], cidx_mcq)
    _add(
        {
            "difficulty": 1,
            "difficulty_label": "easy",
            "question_type": "mcq",
            "text": f"Which statement accurately summarizes {concept_name} as presented on {page_ref}?",
            "options": opts_mcq,
            "correct_idx": cidx_mcq,
            "explanation": f"On {page_ref}, {concept_name} is explained as: {description}",
            "misconceptions": misc_mcq,
            "answer_data": None,
        },
        description,
    )

    # 3. Easy — Fill in the blank (keyword recall from concept name or key term)
    key_words = [w.strip(".,:;()") for w in concept_name.split() if len(w) >= 3]
    target_blank = key_words[-1] if key_words else concept_name
    _add(
        {
            "difficulty": 1,
            "difficulty_label": "easy",
            "question_type": "fill_blank",
            "text": f"Fill in the blank: The concept in {unit_name} described as \"{_truncate(description, 150)}\" is ____.",
            "options": [concept_name, other_names[0], other_names[1], other_names[2]],
            "correct_idx": 0,
            "explanation": f"The correct concept is {concept_name} ({page_ref}).",
            "misconceptions": {
                "1": f"You named {other_names[0]} instead of {concept_name}.",
                "2": f"You named {other_names[1]} instead of {concept_name}.",
                "3": f"You named {other_names[2]} instead of {concept_name}.",
            },
            "answer_data": {
                "accepted_answers": [concept_name.lower(), target_blank.lower()],
                "display_answer": concept_name,
            },
        },
        concept_name,
    )

    # 4. Intermediate — Assertion & Reasoning
    cidx_ar = 0
    _add(
        {
            "difficulty": 2,
            "difficulty_label": "intermediate",
            "question_type": "assertion_reason",
            "text": (
                f"Assertion (A): {concept_name} is essential in {unit_name}. "
                f"Reason (R): {_truncate(fact2, 140)}"
            ),
            "options": [
                "Both A and R are true, and R correctly explains A",
                "Both A and R are true, but R does not explain A",
                "A is true, but R is false",
                "A is false, but R is true",
            ],
            "correct_idx": cidx_ar,
            "explanation": f"Both statements hold based on {page_ref}: {fact2}",
            "misconceptions": {
                "1": "The reason directly supports the role of this concept in the unit.",
                "2": "The reason statement comes directly from the uploaded material.",
                "3": "Both the assertion and the supporting reason are true.",
            },
            "answer_data": None,
        },
        "assertion_both_true_explains",
    )

    # 5. Intermediate — Multiple-Select
    ms_opts = [
        _truncate(fact1, 100),
        _truncate(fact2, 100),
        _truncate(other_facts[1], 100),
        _truncate(other_facts[2], 100),
    ]
    _add(
        {
            "difficulty": 2,
            "difficulty_label": "intermediate",
            "question_type": "multi_select",
            "text": f"Select ALL statements that accurately apply to {concept_name}:",
            "options": ms_opts,
            "correct_idx": 0,
            "explanation": f"Both statements 1 and 2 are grounded in {page_ref} for {concept_name}.",
            "misconceptions": {
                "1": "Be sure to select every true statement for this concept.",
                "2": f"Statement 3 belongs to another topic, not {concept_name}.",
                "3": f"Statement 4 belongs to another topic, not {concept_name}.",
            },
            "answer_data": {"correct_indices": [0, 1]},
        },
        "multi_0_1",
    )

    # 6. Advanced — Scenario / Application
    cidx_scen = (concept_idx + 2) % 4
    opts_scen, misc_scen = _build_4_options(
        f"Apply {concept_name}: {_truncate(fact3, 85)}",
        [
            f"Ignore {concept_name} and use {other_names[0]} only",
            f"Assume {other_facts[3]}",
            "Skip prerequisite checks and guess the outcome",
        ],
        cidx_scen,
    )
    _add(
        {
            "difficulty": 3,
            "difficulty_label": "advanced",
            "question_type": "scenario",
            "text": f"Scenario: A student is solving a {unit_name} problem involving {concept_name}. Which approach is valid?",
            "options": opts_scen,
            "correct_idx": cidx_scen,
            "explanation": f"Applying {concept_name} directly follows {page_ref}: {fact3}",
            "misconceptions": misc_scen,
            "answer_data": None,
        },
        opts_scen[cidx_scen],
    )

    # 7. Advanced — Numerical (if PDF sentence has numbers/units) or Error-Identification / Debugging
    num_match = _NUMBER_FACT_RE.search(" ".join(sents))
    if num_match:
        val_str, unit_str = num_match.group(1), num_match.group(2)
        _add(
            {
                "difficulty": 3,
                "difficulty_label": "advanced",
                "question_type": "numerical",
                "text": (
                    f"Numerical check ({page_ref}): In the {concept_name} example "
                    f"\"{_truncate(fact1, 140)}\", what numerical value (in {unit_str}) is stated?"
                ),
                "options": [
                    f"{val_str} {unit_str}",
                    f"{float(val_str) * 2:g} {unit_str}",
                    f"{max(0.5, float(val_str) / 2):g} {unit_str}",
                    f"{float(val_str) + 10:g} {unit_str}",
                ],
                "correct_idx": 0,
                "explanation": f"From {page_ref}: {fact1}",
                "misconceptions": {
                    "1": "You doubled the value stated in the example.",
                    "2": "You halved the value stated in the example.",
                    "3": "Check the exact figure given in the source text.",
                },
                "answer_data": {
                    "numeric_value": float(val_str),
                    "tolerance": max(0.01, abs(float(val_str)) * 0.02),
                    "display_answer": f"{val_str} {unit_str}",
                },
            },
            f"{val_str} {unit_str}",
        )
    else:
        cidx_dbg = (concept_idx + 3) % 4
        opts_dbg, misc_dbg = _build_4_options(
            f"Verify {concept_name} conditions before concluding",
            [
                f"Assume {concept_name} holds even when its premises fail",
                f"Substitute {other_names[0]} without checking definitions",
                "Omit units and boundary checks",
            ],
            cidx_dbg,
        )
        _add(
            {
                "difficulty": 3,
                "difficulty_label": "advanced",
                "question_type": "debugging",
                "text": f"Error identification: A classmate misapplied {concept_name} in a {unit_name} solution. What should they fix first?",
                "options": opts_dbg,
                "correct_idx": cidx_dbg,
                "explanation": f"Correcting the mistake requires checking {concept_name} conditions ({page_ref}).",
                "misconceptions": misc_dbg,
                "answer_data": None,
            },
            opts_dbg[cidx_dbg],
        )

    # 8. Expert — Match the Following / Synthesis
    p1 = (concept_name, _truncate(description, 75))
    p2 = (other_names[0], _truncate(other_facts[0], 75))
    p3 = (other_names[1], _truncate(other_facts[1], 75))
    _add(
        {
            "difficulty": 3,
            "difficulty_label": "expert",
            "question_type": "matching",
            "text": f"Match each {unit_name} concept with its accurate description:",
            "options": [p1[1], p2[1], p3[1], f"Unrelated to {unit_name}"],
            "correct_idx": 0,
            "explanation": f"{concept_name} matches '{p1[1]}' ({page_ref}).",
            "misconceptions": {
                "1": f"That description belongs to {other_names[0]}.",
                "2": f"That description belongs to {other_names[1]}.",
                "3": "All listed concepts belong to this chapter.",
            },
            "answer_data": {
                "pairs": {p1[0]: p1[1], p2[0]: p2[1], p3[0]: p3[1]},
                "prompts": [p1[0], p2[0], p3[0]],
                "choices": [p2[1], p1[1], p3[1]],
            },
        },
        f"match_{concept_name}",
    )

    return generated

