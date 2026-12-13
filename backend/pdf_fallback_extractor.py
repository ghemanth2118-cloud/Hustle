"""Structured PDF-to-units, concepts, learning guides, and diverse question bank extractor."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

try:
    from backend.ai.output_schemas import (
        ConceptExtractionOutput,
        ExtractedConceptItem,
    )
    from backend.learning_content import (
        build_detailed_learning_guide,
        generate_diverse_concept_questions,
    )
except ImportError:
    from ai.output_schemas import (
        ConceptExtractionOutput,
        ExtractedConceptItem,
    )
    from learning_content import (
        build_detailed_learning_guide,
        generate_diverse_concept_questions,
    )

_STOP_HEADINGS = {
    "table of contents",
    "contents",
    "index",
    "references",
    "bibliography",
    "acknowledgements",
    "appendix",
    "summary",
    "exercises",
    "practice problems",
    "chapter",
    "section",
    "introduction",
    "overview",
}

_UNIT_HEADER_RE = re.compile(r"^(?:unit|chapter|module|part)\s*\d*[:.\-\s]+(.+)$", re.I)


@dataclass(frozen=True)
class _PageSection:
    page: int
    unit_name: str
    title: str
    sentences: list[str]


def _split_pages(raw_text: str) -> list[tuple[int, str]]:
    chunks = re.split(r"(?=\[Page \d+\])", raw_text)
    pages: list[tuple[int, str]] = []
    for chunk in chunks:
        stripped = chunk.strip()
        if not stripped:
            continue
        m = re.match(r"\[Page (\d+)\]\s*(.*)", stripped, flags=re.DOTALL)
        if m:
            pages.append((int(m.group(1)), m.group(2).strip()))
        else:
            pages.append((1, stripped))
    return pages or [(1, raw_text.strip())]


def _clean_sentence(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _extract_sentences(text: str) -> list[str]:
    raw_sents = re.split(r"(?<=[.!?])\s+|\n+", text)
    out: list[str] = []
    for s in raw_sents:
        cleaned = _clean_sentence(s)
        if 25 <= len(cleaned) <= 280 and any(ch.isalpha() for ch in cleaned):
            out.append(cleaned)
    return out


def _looks_like_heading(line: str) -> str | None:
    cleaned = _clean_sentence(line)
    if not cleaned or len(cleaned) < 3 or len(cleaned) > 72:
        return None
    if cleaned.endswith((".", "?", "!", ";", ",")):
        return None
    stripped = re.sub(
        r"^(?:chapter|section|unit|module|part)?\s*\d+(?:\.\d+)*[:.\-)\s]+",
        "",
        cleaned,
        flags=re.I,
    ).strip()
    words = stripped.split()
    if not (1 <= len(words) <= 7):
        return None
    if stripped.lower() in _STOP_HEADINGS:
        return None
    if not any(ch.isalpha() for ch in stripped):
        return None
    return stripped.title() if stripped.islower() or stripped.isupper() else stripped


def _extract_definition_candidates(sentences: list[str]) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    pattern = re.compile(
        r"^([A-Z][A-Za-z0-9\-\s]{2,40}?)\s+(?:is|are|refers to|means|describes|represents|equals)\s+(.+)$"
    )
    for sent in sentences:
        m = pattern.match(sent)
        if not m:
            continue
        term = _clean_sentence(m.group(1))
        words = term.split()
        if 1 <= len(words) <= 4 and term.lower() not in _STOP_HEADINGS:
            results.append((term, sent))
    return results


def _collect_sections(raw_text: str, page_count: int) -> list[_PageSection]:
    pages = _split_pages(raw_text)
    sections: list[_PageSection] = []
    seen_titles: set[str] = set()

    def _default_unit(pnum: int) -> str:
        bucket = ((pnum - 1) // 3) + 1
        return f"Unit {bucket}"

    current_unit: str | None = None
    for page_num, body in pages:
        lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
        current_title: str | None = None
        current_lines: list[str] = []

        for line in lines:
            u_match = _UNIT_HEADER_RE.match(line)
            if u_match and len(line) <= 72:
                current_unit = _clean_sentence(line)
                continue

            heading = _looks_like_heading(line)
            if heading and heading.lower() not in seen_titles:
                if current_title and current_lines:
                    sents = _extract_sentences("\n".join(current_lines))
                    if sents:
                        sections.append(
                            _PageSection(
                                page=page_num,
                                unit_name=current_unit or _default_unit(page_num),
                                title=current_title,
                                sentences=sents,
                            )
                        )
                current_title = heading
                seen_titles.add(heading.lower())
                current_lines = []
            else:
                current_lines.append(line)

        if current_title and current_lines:
            sents = _extract_sentences("\n".join(current_lines))
            if sents:
                sections.append(
                    _PageSection(
                        page=page_num,
                        unit_name=current_unit or _default_unit(page_num),
                        title=current_title,
                        sentences=sents,
                    )
                )

    # Supplement with definition-based concepts if document had sparse headings
    if len(sections) < 5:
        for page_num, body in pages:
            page_sents = _extract_sentences(body)
            for term, def_sent in _extract_definition_candidates(page_sents):
                if term.lower() in seen_titles:
                    continue
                seen_titles.add(term.lower())
                related = [s for s in page_sents if term.lower() in s.lower()][:5]
                if def_sent not in related:
                    related.insert(0, def_sent)
                sections.append(
                    _PageSection(
                        page=page_num,
                        unit_name=_default_unit(page_num),
                        title=term,
                        sentences=related or page_sents[:4],
                    )
                )

    # Page-level fallback if still < 4
    if len(sections) < 4:
        for page_num, body in pages:
            page_sents = _extract_sentences(body)
            if not page_sents:
                continue
            first_words = [w.strip(".,:;()[]{}\"'") for w in page_sents[0].split()[:4]]
            title = " ".join(w for w in first_words if w)[:48] or f"Topic Page {page_num}"
            if title.lower() in seen_titles:
                title = f"{title} (p.{page_num})"
            seen_titles.add(title.lower())
            sections.append(
                _PageSection(
                    page=page_num,
                    unit_name=_default_unit(page_num),
                    title=title,
                    sentences=page_sents[:6],
                )
            )

    return sections[:40]


def _truncate_desc(text: str, limit: int = 180) -> str:
    cleaned = _clean_sentence(text)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def extract_rich_from_pdf_text(
    raw_text: str,
    page_count: int,
) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]] | None:
    """Extract units, concepts with 15-section learning guides, prerequisites, and diverse MCQs."""
    sections = _collect_sections(raw_text, page_count)
    if len(sections) < 3:
        return None

    concept_dicts: list[dict[str, Any]] = []
    for idx, sec in enumerate(sections):
        prereqs: list[str] = []
        if idx > 0:
            prereqs.append(sections[idx - 1].title[:115])
        if idx >= 3 and idx % 2 == 0:
            prereqs.append(sections[idx - 2].title[:115])

        name = sec.title[:115]
        desc = _truncate_desc(sec.sentences[0], 180)
        concept_dicts.append(
            {
                "name": name,
                "description": desc,
                "unit_name": sec.unit_name,
                "source_page": min(max(1, sec.page), max(1, page_count)),
                "weight": 3 if idx in (0, len(sections) - 1) else 2,
                "order_index": idx + 1,
                "prerequisites": prereqs,
                "sentences": sec.sentences,
            }
        )

    questions_by_concept: dict[str, list[dict[str, Any]]] = {}
    for idx, cdict in enumerate(concept_dicts):
        downstream_names = [
            other["name"]
            for other in concept_dicts
            if cdict["name"] in other["prerequisites"]
        ]
        related = list(dict.fromkeys(cdict["prerequisites"] + downstream_names))[:4]
        qs = generate_diverse_concept_questions(
            concept_name=cdict["name"],
            description=cdict["description"],
            unit_name=cdict["unit_name"],
            source_page=cdict["source_page"],
            source_sentences=cdict["sentences"],
            other_concepts=concept_dicts,
            concept_idx=idx,
        )
        questions_by_concept[cdict["name"]] = qs
        cdict["learning_guide"] = build_detailed_learning_guide(
            name=cdict["name"],
            description=cdict["description"],
            unit_name=cdict["unit_name"],
            source_page=cdict["source_page"],
            source_sentences=cdict["sentences"],
            prerequisites=cdict["prerequisites"],
            related_concepts=related,
            practice_prompts=[q["text"] for q in qs[:3]],
        )

    return concept_dicts, questions_by_concept


def extract_from_pdf_text(
    raw_text: str,
    page_count: int,
) -> tuple[ConceptExtractionOutput, dict[str, list[dict[str, Any]]]] | None:
    """Backward-compatible wrapper returning ConceptExtractionOutput + diverse questions."""
    rich = extract_rich_from_pdf_text(raw_text, page_count)
    if rich is None:
        return None
    concept_dicts, questions_by_concept = rich
    items = [
        ExtractedConceptItem(
            name=c["name"],
            description=c["description"],
            source_page=c["source_page"],
            weight=c["weight"],
            prerequisites=c["prerequisites"],
        )
        for c in concept_dicts[:15]
    ]
    return ConceptExtractionOutput(concepts=items), questions_by_concept
