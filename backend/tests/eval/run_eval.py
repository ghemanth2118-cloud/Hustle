"""Retrieval-only baseline evaluation script for the Kinematics PDF eval set."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.config import MIN_RELEVANCE_SCORE, RAG_CHUNK_OVERLAP_TOKENS, RAG_CHUNK_SIZE_TOKENS
from backend.rag.rag_pipeline import RagPipeline


def _chunk_hits_expected(chunk_page_start: int, chunk_page_end: int, expected_pages: list[int]) -> bool:
    return any(chunk_page_start <= p <= chunk_page_end for p in expected_pages)


def main() -> int:
    eval_path = Path(__file__).resolve().parent / "rag_eval.json"
    eval_data = json.loads(eval_path.read_text(encoding="utf-8"))
    pdf_path = REPO_ROOT / eval_data["pdf_path"]
    questions = eval_data["questions"]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        pipeline = RagPipeline(
            persist_directory=Path(tmpdir) / "chroma_eval",
            collection_name="kinematics_eval",
        )
        index_res = pipeline.index_pdf(pdf_path.read_bytes(), filename=pdf_path.name)
        print(
            f"Indexed {pdf_path.name}: doc_id={index_res.document_id[:12]}... "
            f"pages={index_res.page_count} chunks={index_res.chunk_count} "
            f"model={index_res.embedding_model}"
        )
        print(
            f"Config: MIN_RELEVANCE_SCORE={MIN_RELEVANCE_SCORE}, "
            f"chunk_size={RAG_CHUNK_SIZE_TOKENS}, chunk_overlap={RAG_CHUNK_OVERLAP_TOKENS}\n"
        )

        answerable = [q for q in questions if q["expected_status"] == "ok"]
        unanswerable = [q for q in questions if q["expected_status"] == "insufficient_evidence"]

        hits_at = {1: 0, 3: 0, 5: 0}
        misses: list[dict[str, object]] = []
        rejected_correctly = 0
        false_accepts: list[dict[str, object]] = []

        for item in answerable:
            res = pipeline.retrieve_context(item["question"], index_res.document_id, top_k=5)
            expected = item["expected_pages"]

            hit_1 = res.status == "ok" and len(res.chunks) >= 1 and _chunk_hits_expected(
                res.chunks[0].page_start, res.chunks[0].page_end, expected
            )
            hit_3 = res.status == "ok" and any(
                _chunk_hits_expected(c.page_start, c.page_end, expected) for c in res.chunks[:3]
            )
            hit_5 = res.status == "ok" and any(
                _chunk_hits_expected(c.page_start, c.page_end, expected) for c in res.chunks[:5]
            )

            if hit_1:
                hits_at[1] += 1
            if hit_3:
                hits_at[3] += 1
            if hit_5:
                hits_at[5] += 1

            if not hit_1:
                misses.append(
                    {
                        "id": item["id"],
                        "question": item["question"],
                        "expected_pages": expected,
                        "status": res.status,
                        "best_score": round(res.best_score, 4),
                        "hit_3": hit_3,
                        "hit_5": hit_5,
                        "retrieved": [
                            {
                                "chunk_id": c.chunk_id,
                                "pages": [c.page_start, c.page_end],
                                "score": round(c.score, 4),
                                "preview": " ".join(c.text.split())[:100],
                            }
                            for c in res.chunks
                        ],
                    }
                )

        for item in unanswerable:
            res = pipeline.retrieve_context(item["question"], index_res.document_id, top_k=5)
            if res.status == "insufficient_evidence":
                rejected_correctly += 1
            else:
                false_accepts.append(
                    {
                        "id": item["id"],
                        "question": item["question"],
                        "status": res.status,
                        "best_score": round(res.best_score, 4),
                        "retrieved": [
                            {
                                "chunk_id": c.chunk_id,
                                "pages": [c.page_start, c.page_end],
                                "score": round(c.score, 4),
                                "preview": " ".join(c.text.split())[:100],
                            }
                            for c in res.chunks[:3]
                        ],
                    }
                )

        n_ans = len(answerable)
        n_unans = len(unanswerable)
        print("=== BASELINE RETRIEVAL METRICS ===")
        print(f"Answerable questions: {n_ans}")
        print(f"Top-1 hit rate: {hits_at[1]}/{n_ans} ({100.0 * hits_at[1] / n_ans:.1f}%)")
        print(f"Top-3 hit rate: {hits_at[3]}/{n_ans} ({100.0 * hits_at[3] / n_ans:.1f}%)")
        print(f"Top-5 hit rate: {hits_at[5]}/{n_ans} ({100.0 * hits_at[5] / n_ans:.1f}%)")
        print(
            f"Unanswerable rejected: {rejected_correctly}/{n_unans} "
            f"({100.0 * rejected_correctly / n_unans:.1f}%)"
        )

        print("\n=== ANSWERABLE MISSES (TOP-1) ===")
        if not misses:
            print("None.")
        else:
            for m in misses:
                print(
                    f"- {m['id']} (expected pages={m['expected_pages']}, "
                    f"status={m['status']}, best_score={m['best_score']}, "
                    f"hit_3={m['hit_3']}, hit_5={m['hit_5']}): {m['question']}"
                )
                for r in m["retrieved"]:
                    print(
                        f"    -> p.{r['pages'][0]} score={r['score']} "
                        f"[{r['preview']}...]"
                    )

        print("\n=== UNANSWERABLE FALSE ACCEPTS ===")
        if not false_accepts:
            print("None.")
        else:
            for f in false_accepts:
                print(
                    f"- {f['id']} (status={f['status']}, best_score={f['best_score']}): "
                    f"{f['question']}"
                )
                for r in f["retrieved"]:
                    print(
                        f"    -> p.{r['pages'][0]} score={r['score']} "
                        f"[{r['preview']}...]"
                    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
