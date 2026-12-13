"""End-to-end API tests for Hustle document, quiz, diagnosis, revision, and dashboard endpoints."""

from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from backend.config import PDF_MAX_BYTES, Settings
from backend.db import Concept, Document, Question, create_db_engine, init_db
from backend.main import create_app


def _make_pdf(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for content in pages:
        page = doc.new_page()
        if content:
            page.insert_textbox(pymupdf.Rect(50, 50, 545, 780), content, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def api_client(tmp_path: Path):
    """Create an isolated FastAPI TestClient backed by a temporary SQLite database."""
    db_file = tmp_path / "test_api.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )

    import backend.db as db_mod
    import backend.schemas as schemas_mod
    import backend.routes_documents as routes_doc_mod
    import backend.routes_quiz as routes_quiz_mod
    import backend.routes_progress as routes_prog_mod

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Override get_db across routers
    app.dependency_overrides[db_mod.get_db] = override_get_db
    for mod in (schemas_mod, routes_doc_mod, routes_quiz_mod, routes_prog_mod):
        app.dependency_overrides[mod.get_db] = override_get_db

    with TestClient(app) as client:
        yield client, TestingSessionLocal

    test_engine.dispose()


def test_cors_allows_5173_and_3000(api_client) -> None:
    """CORS allows both http://localhost:5173 and http://localhost:3000."""
    client, _ = api_client
    for origin in ("http://localhost:5173", "http://localhost:3000"):
        resp = client.options(
            "/demo/load",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "X-Student-Id,Content-Type",
            },
        )
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == origin


def test_production_frontend_is_in_default_cors_origins(monkeypatch) -> None:
    """The deployed Vercel origin is allowed when no host override is set."""
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    default_origins = Settings(_env_file=None).FRONTEND_ORIGIN.split(",")
    assert "https://hustle-gamma.vercel.app" in default_origins


def test_demo_load_documents_status_and_graph(api_client) -> None:
    """POST /demo/load seeds Kinematics and exposes /documents, /status, and /graph."""
    client, _ = api_client

    load_res = client.post("/demo/load")
    assert load_res.status_code == 200
    body = load_res.json()
    assert body["status"] == "ready"
    doc_id = body["document_id"]

    docs_res = client.get("/documents")
    assert docs_res.status_code == 200
    docs = docs_res.json()["documents"]
    assert len(docs) == 1
    assert docs[0]["id"] == doc_id
    assert docs[0]["title"] == "Kinematics.pdf"
    assert docs[0]["subject"] == "Physics"
    assert 12 <= docs[0]["concept_count"] <= 15

    status_res = client.get(f"/documents/{doc_id}/status")
    assert status_res.status_code == 200
    assert status_res.json() == {
        "document_id": doc_id,
        "status": "ready",
        "step": "Ready",
        "progress": 1.0,
        "error_message": None,
    }

    assert client.get("/documents/9999/status").status_code == 404

    graph_res = client.get(f"/documents/{doc_id}/graph")
    assert graph_res.status_code == 200
    graph = graph_res.json()
    assert graph["document_id"] == doc_id
    assert 12 <= len(graph["nodes"]) <= 15
    assert all(n["status"] == "untested" and n["attempts"] == 0 for n in graph["nodes"])
    assert len(graph["edges"]) > 0
    assert all("from" in e and "to" in e for e in graph["edges"])

    assert client.get("/documents/9999/graph").status_code == 404


def test_upload_valid_and_invalid_files(api_client) -> None:
    """POST /upload validates PDFs and falls back cleanly when LLM is unavailable."""
    client, _ = api_client

    # Invalid extension
    r_txt = client.post("/upload", files={"file": ("notes.txt", b"hello world", "text/plain")})
    assert r_txt.status_code == 400
    assert r_txt.json()["error"]["code"] == "INVALID_FILE"

    # Oversized (>20 MB)
    r_big = client.post(
        "/upload",
        files={"file": ("huge.pdf", b"%PDF-1.4\n" + b"0" * PDF_MAX_BYTES, "application/pdf")},
    )
    assert r_big.status_code == 400
    assert r_big.json()["error"]["code"] == "INVALID_FILE"

    # Empty / scanned PDF
    empty_pdf = _make_pdf(["", "   "])
    r_empty = client.post("/upload", files={"file": ("scan.pdf", empty_pdf, "application/pdf")})
    assert r_empty.status_code == 400
    assert r_empty.json()["error"]["code"] == "INVALID_FILE"

    # Valid PDF (>= 500 chars)
    valid_pdf = _make_pdf([
        "Kinematics describes motion in one and two dimensions using vectors and scalars. " * 12
    ])
    r_ok = client.post(
        "/upload",
        files={"file": ("chapter1.pdf", valid_pdf, "application/pdf")},
        data={"subject": "Physics"},
    )
    assert r_ok.status_code == 202
    up = r_ok.json()
    assert up["status"] == "extracting"
    doc_id = up["document_id"]

    # TestClient runs BackgroundTasks synchronously before returning
    st = client.get(f"/documents/{doc_id}/status")
    assert st.status_code == 200
    assert st.json()["status"] == "ready"

    gr = client.get(f"/documents/{doc_id}/graph")
    assert gr.status_code == 200
    assert len(gr.json()["nodes"]) >= 12


def test_not_ready_document_returns_409(api_client) -> None:
    """GET /graph and POST /quiz/start return 409 NOT_READY when document is still extracting."""
    client, session_factory = api_client
    with session_factory() as db:
        doc = Document(
            student_id=1,
            title="Pending.pdf",
            subject="Physics",
            status="extracting",
            raw_text="Pending text",
            page_count=1,
            is_demo=False,
        )
        db.add(doc)
        db.commit()
        doc_id = doc.id

    g_res = client.get(f"/documents/{doc_id}/graph")
    assert g_res.status_code == 409
    assert g_res.json()["error"]["code"] == "NOT_READY"

    q_res = client.post("/quiz/start", json={"document_id": doc_id, "concept_id": None})
    assert q_res.status_code == 409
    assert q_res.json()["error"]["code"] == "NOT_READY"


def test_full_quiz_root_cause_gaps_revision_and_dashboard_flow(api_client) -> None:
    """Full demo flow: Demo -> Quiz (Projectile Motion -> Vector Components -> Vectors) -> Gaps -> Revision -> Dashboard."""
    client, session_factory = api_client

    doc_id = client.post("/demo/load").json()["document_id"]
    graph = client.get(f"/documents/{doc_id}/graph").json()
    nodes_by_name = {n["name"]: n for n in graph["nodes"]}

    # Initially no gaps
    empty_gaps = client.get(f"/gaps/{doc_id}")
    assert empty_gaps.status_code == 200
    assert empty_gaps.json() == {"document_id": doc_id, "gaps": []}

    # Start focused quiz on Projectile Motion
    pm_id = nodes_by_name["Projectile Motion"]["id"]
    start_res = client.post(
        "/quiz/start",
        json={"document_id": doc_id, "concept_id": pm_id, "total_questions": 4},
    )
    assert start_res.status_code == 200
    start_body = start_res.json()
    session_id = start_body["session_id"]
    q1 = start_body["question"]
    assert q1["concept_id"] == pm_id
    assert "correct_idx" not in q1

    with session_factory() as db:
        q_lookup = {q.id: q for q in db.scalars(select(Question))}

    def wrong_idx_for(qid: int) -> int:
        cidx = q_lookup[qid].correct_idx
        return (cidx + 1) % 4

    # Q1: Projectile Motion -> WRONG
    a1 = client.post(
        "/quiz/answer",
        json={
            "session_id": session_id,
            "question_id": q1["id"],
            "chosen_idx": wrong_idx_for(q1["id"]),
            "time_taken_ms": 5200,
        },
    )
    assert a1.status_code == 200
    b1 = a1.json()
    assert b1["is_correct"] is False
    assert b1["correct_idx"] == q_lookup[q1["id"]].correct_idx
    assert b1["misconception"]
    assert b1["mastery"]["status"] == "red"
    assert b1["root_cause"] is None
    assert b1["finished"] is False
    q2 = b1["next_question"]
    assert q2["concept_id"] == nodes_by_name["Vector Components"]["id"]
    assert "correct_idx" not in q2

    # Duplicate answer -> 422 VALIDATION_ERROR
    dup = client.post(
        "/quiz/answer",
        json={
            "session_id": session_id,
            "question_id": q1["id"],
            "chosen_idx": 0,
            "time_taken_ms": 1000,
        },
    )
    assert dup.status_code == 422
    assert dup.json()["error"]["code"] == "VALIDATION_ERROR"

    # Q2: Vector Components -> WRONG
    a2 = client.post(
        "/quiz/answer",
        json={
            "session_id": session_id,
            "question_id": q2["id"],
            "chosen_idx": wrong_idx_for(q2["id"]),
            "time_taken_ms": 4500,
        },
    )
    assert a2.status_code == 200
    b2 = a2.json()
    assert b2["is_correct"] is False
    assert b2["root_cause"]["concept_id"] == nodes_by_name["Vector Components"]["id"]
    q3 = b2["next_question"]
    assert q3["concept_id"] == nodes_by_name["Vectors"]["id"]

    # Q3: Vectors -> WRONG (root confirmed!)
    a3 = client.post(
        "/quiz/answer",
        json={
            "session_id": session_id,
            "question_id": q3["id"],
            "chosen_idx": wrong_idx_for(q3["id"]),
            "time_taken_ms": 4800,
        },
    )
    assert a3.status_code == 200
    b3 = a3.json()
    assert b3["is_correct"] is False
    assert b3["root_cause"]["concept_id"] == nodes_by_name["Vectors"]["id"]
    assert [step["name"] for step in b3["root_cause"]["path"]] == [
        "Vectors",
        "Vector Components",
        "Projectile Motion",
    ]
    q4 = b3["next_question"]
    assert q4 is not None

    # Q4: Answer CORRECT -> finishes session, misconception & root_cause must be null
    a4 = client.post(
        "/quiz/answer",
        json={
            "session_id": session_id,
            "question_id": q4["id"],
            "chosen_idx": q_lookup[q4["id"]].correct_idx,
            "time_taken_ms": 3500,
        },
    )
    assert a4.status_code == 200
    b4 = a4.json()
    assert b4["is_correct"] is True
    assert b4["misconception"] is None
    assert b4["root_cause"] is None
    assert b4["finished"] is True
    assert b4["next_question"] is None
    assert b4["progress"] == {"answered": 4, "total": 4}

    # Quiz summary
    sum_res = client.get(f"/quiz/{session_id}/summary")
    assert sum_res.status_code == 200
    summary = sum_res.json()
    assert summary["score"] == {"correct": 1, "total": 4}
    assert summary["concepts_tested"] == 3
    newly_red_names = {item["name"] for item in summary["newly_red"]}
    assert "Projectile Motion" in newly_red_names
    assert "Vector Components" in newly_red_names

    assert client.get("/quiz/9999/summary").status_code == 404

    # Gap analysis
    gaps_res = client.get(f"/gaps/{doc_id}")
    assert gaps_res.status_code == 200
    gaps_by_name = {g["name"]: g for g in gaps_res.json()["gaps"]}
    assert set(gaps_by_name.keys()) == {"Projectile Motion", "Vector Components", "Vectors"}
    assert gaps_by_name["Projectile Motion"]["root_cause"]["name"] == "Vectors"
    assert gaps_by_name["Vector Components"]["root_cause"]["name"] == "Vectors"
    assert gaps_by_name["Vectors"]["root_cause"] is None

    # Revision schedule: Vectors must be first (root cause of 2 weak topics)
    rev_res = client.get("/revision")
    assert rev_res.status_code == 200
    rev = rev_res.json()
    assert len(rev["today"]) == 3
    assert rev["today"][0]["name"] == "Vectors"
    assert "2 weak topics" in rev["today"][0]["reason"]

    # Complete revision for Vectors -> moves to upcoming, score unchanged
    vectors_id = nodes_by_name["Vectors"]["id"]
    vectors_score_before = next(
        n["mastery"]
        for n in client.get(f"/documents/{doc_id}/graph").json()["nodes"]
        if n["id"] == vectors_id
    )
    comp_res = client.post(f"/revision/{vectors_id}/complete")
    assert comp_res.status_code == 200
    assert comp_res.json()["concept_id"] == vectors_id

    vectors_score_after = next(
        n["mastery"]
        for n in client.get(f"/documents/{doc_id}/graph").json()["nodes"]
        if n["id"] == vectors_id
    )
    assert vectors_score_after == vectors_score_before

    rev_after = client.get("/revision").json()
    assert all(item["concept_id"] != vectors_id for item in rev_after["today"])
    assert any(item["concept_id"] == vectors_id for item in rev_after["upcoming"])

    assert client.post("/revision/9999/complete").status_code == 404

    # Dashboard
    dash_res = client.get("/dashboard")
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["readiness"]["label"] == "estimate"
    assert 0 <= dash["readiness"]["value"] <= 100
    counts = dash["counts"]
    assert sum(counts.values()) == len(graph["nodes"])
    assert dash["streak_days"] >= 1
    assert dash["today_tasks"] == len(rev_after["today"])
    assert len(dash["mastery_trend"]) >= 1
    assert len(dash["recent_activity"]) >= 1


def test_upload_kinematics_pdf_indexes_and_extracts_pdf_concepts(api_client, tmp_path: Path) -> None:
    """Uploading kinematics_chapter.pdf runs RagPipeline + GenerationService and saves PDF concepts (not seed)."""
    import json
    import httpx
    from backend.ai.generation_service import GenerationService
    from backend.ai.model_registry import ModelRegistry
    from backend.ai.ollama_provider import OllamaProvider
    from backend.rag.rag_pipeline import RagPipeline
    from backend.seed.kinematics_data import SEED_CONCEPTS
    import backend.routes_documents as routes_doc_mod

    client, session_factory = api_client
    pdf_path = Path(__file__).resolve().parents[2] / "backend" / "tests" / "eval" / "kinematics_chapter.pdf"
    pdf_bytes = pdf_path.read_bytes()

    extracted_concepts = [
        {
            "name": "Circular Track Displacement",
            "description": "Zero net displacement after completing a full circular lap.",
            "source_page": 1,
            "weight": 2,
            "prerequisites": ["45-Degree Projectile Range"],  # cycle-closing edge to test remove_cycles
        },
        {
            "name": "Position-Time Slope",
            "description": "Instantaneous velocity given by the tangent slope of an x-t graph.",
            "source_page": 8,
            "weight": 3,
            "prerequisites": ["Circular Track Displacement"],
        },
        {
            "name": "Peak Free-Fall Acceleration",
            "description": "Constant 9.8 m/s^2 downward gravity even when peak velocity is zero.",
            "source_page": 5,
            "weight": 2,
            "prerequisites": ["Position-Time Slope"],
        },
        {
            "name": "45-Degree Projectile Range",
            "description": "Maximum horizontal range on level ground achieved at 45 degrees.",
            "source_page": 6,
            "weight": 3,
            "prerequisites": ["Peak Free-Fall Acceleration"],
        },
    ]

    def _mock_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        user_msg = body["messages"][-1]["content"]
        if "Extract the concepts now." in user_msg:
            return httpx.Response(
                200,
                json={"model": "qwen2.5:1.5b", "message": {"content": json.dumps({"concepts": extracted_concepts})}},
            )
        # Question generation for a concept
        concept_line = user_msg.splitlines()[0]
        cname = concept_line.replace("Concept:", "").strip()
        q_templates = {
            1: f"Define {cname} as introduced in the kinematics chapter.",
            2: f"How does a student apply {cname} when analyzing motion problems?",
            3: f"Why is {cname} critical for solving multi-step physics scenarios?",
        }
        qs = [
            {
                "difficulty": d,
                "text": q_templates[d],
                "options": [f"Opt A {d}", f"Opt B {d}", f"Opt C {d}", f"Opt D {d}"],
                "correct_idx": 1,
                "misconceptions": {
                    "0": f"Wrong option 0 for {cname}.",
                    "2": f"Wrong option 2 for {cname}.",
                    "3": f"Wrong option 3 for {cname}.",
                },
                "explanation": f"Option B is supported by {cname} in the chapter.",
            }
            for d in (1, 2, 3)
        ]
        return httpx.Response(
            200,
            json={"model": "qwen2.5:1.5b", "message": {"content": json.dumps({"questions": qs})}},
        )

    provider = OllamaProvider(
        registry=ModelRegistry(primary_model="qwen2.5:1.5b"),
        transport=httpx.MockTransport(_mock_handler),
    )
    gen_service = GenerationService(provider=provider, model_name="qwen2.5:1.5b", max_retries=0)
    rag_pipeline = RagPipeline(
        persist_directory=tmp_path / "chroma_upload_test",
        collection_name="upload_test",
    )

    orig_rag = routes_doc_mod.get_upload_rag_pipeline
    orig_gen = routes_doc_mod.get_upload_generation_service
    routes_doc_mod.get_upload_rag_pipeline = lambda: rag_pipeline
    routes_doc_mod.get_upload_generation_service = lambda: gen_service
    try:
        up_res = client.post(
            "/upload",
            files={"file": ("kinematics_chapter.pdf", pdf_bytes, "application/pdf")},
            data={"subject": "Physics"},
        )
        assert up_res.status_code == 202
        doc_id = up_res.json()["document_id"]

        st_res = client.get(f"/documents/{doc_id}/status")
        assert st_res.status_code == 200
        assert st_res.json()["status"] == "ready"

        graph_res = client.get(f"/documents/{doc_id}/graph")
        assert graph_res.status_code == 200
        graph = graph_res.json()
        node_names = {n["name"] for n in graph["nodes"]}

        expected_names = {c["name"] for c in extracted_concepts}
        assert node_names == expected_names
        seed_names = {c["name"] for c in SEED_CONCEPTS}
        assert node_names.isdisjoint(seed_names)

        # Cycle-closing edge (45-Degree Projectile Range -> Circular Track Displacement) was dropped
        # leaving 3 acyclic edges
        assert len(graph["edges"]) == 3

        # Verify 3 MCQs per concept saved in DB
        with session_factory() as db:
            concept_ids = [c.id for c in db.scalars(select(Concept).where(Concept.document_id == doc_id))]
            questions = list(db.scalars(select(Question).where(Question.concept_id.in_(concept_ids))))
            assert len(questions) == len(extracted_concepts) * 3

        # Verify RagPipeline indexed the PDF
        idx_res = rag_pipeline.index_pdf(pdf_bytes, filename="kinematics_chapter.pdf")
        assert idx_res.status == "already_indexed"
    finally:
        routes_doc_mod.get_upload_rag_pipeline = orig_rag
        routes_doc_mod.get_upload_generation_service = orig_gen


def test_upload_custom_pdf_without_llm_extracts_concepts_and_questions_from_pdf(api_client) -> None:
    """Uploading a custom non-Kinematics PDF without Ollama extracts concepts & MCQs from that PDF."""
    client, _ = api_client
    bio_pdf = _make_pdf([
        "Cellular Respiration\n"
        "Cellular Respiration converts glucose and oxygen into usable ATP energy inside eukaryotic cells. "
        "This metabolic pathway occurs across both the cytoplasm and the mitochondria.\n"
        "Glycolysis\n"
        "Glycolysis splits a six-carbon glucose molecule into two pyruvate molecules inside the cytoplasm. "
        "It produces a net gain of two ATP and two NADH molecules without requiring oxygen.\n"
        "Citric Acid Cycle\n"
        "The Citric Acid Cycle oxidizes acetyl-CoA inside the mitochondrial matrix to generate NADH and FADH2. "
        "Carbon dioxide is released as a byproduct during each turn of the cycle.\n"
        "Oxidative Phosphorylation\n"
        "Oxidative Phosphorylation uses the electron transport chain and ATP synthase to produce most cellular ATP. "
        "Oxygen acts as the final electron acceptor to form water.\n"
    ])
    up_res = client.post(
        "/upload",
        files={"file": ("biology_notes.pdf", bio_pdf, "application/pdf")},
        data={"subject": "Biology"},
    )
    assert up_res.status_code == 202
    doc_id = up_res.json()["document_id"]

    st_res = client.get(f"/documents/{doc_id}/status")
    assert st_res.status_code == 200
    assert st_res.json()["status"] == "ready"

    graph = client.get(f"/documents/{doc_id}/graph").json()
    node_names = {n["name"] for n in graph["nodes"]}
    assert "Cellular Respiration" in node_names
    assert "Glycolysis" in node_names
    assert "Citric Acid Cycle" in node_names
    assert "Projectile Motion" not in node_names

    quiz = client.post("/quiz/start", json={"document_id": doc_id, "concept_id": None, "total_questions": 4})
    assert quiz.status_code == 200
    q_text = quiz.json()["question"]["text"]
    assert "uploaded" in q_text.lower() or any(
        term in q_text for term in ("Cellular Respiration", "Glycolysis", "Citric Acid Cycle", "Oxidative Phosphorylation")
    )


def test_quiz_start_scales_total_questions_to_document_concepts(api_client) -> None:
    """Omitting total_questions in /quiz/start scales total to all document/prerequisite questions."""
    client, _ = api_client
    doc_id = client.post("/demo/load").json()["document_id"]
    graph = client.get(f"/documents/{doc_id}/graph").json()
    num_concepts = len(graph["nodes"])

    # Full chapter quiz: covers all questions across all concepts
    full_start = client.post("/quiz/start", json={"document_id": doc_id, "concept_id": None})
    assert full_start.status_code == 200
    assert full_start.json()["progress"]["total"] >= num_concepts * 3

    # Focused root concept (Vectors has no prerequisites -> >= 3 questions)
    vectors_id = next(n["id"] for n in graph["nodes"] if n["name"] == "Vectors")
    root_start = client.post("/quiz/start", json={"document_id": doc_id, "concept_id": vectors_id})
    assert root_start.status_code == 200
    assert root_start.json()["progress"]["total"] >= 3


def test_concept_guide_completion_and_dashboard_analytics(api_client) -> None:
    """Learning guide, concept completion, and real dashboard analytics work end-to-end."""
    client, _ = api_client
    doc_id = client.post("/demo/load").json()["document_id"]
    graph = client.get(f"/documents/{doc_id}/graph").json()
    first_node = graph["nodes"][0]
    cid = first_node["id"]

    guide_res = client.get(f"/concepts/{cid}/guide")
    assert guide_res.status_code == 200
    guide_body = guide_res.json()
    assert guide_body["concept_id"] == cid
    for key in (
        "introduction",
        "detailed_explanation",
        "importance",
        "step_by_step",
        "formulas",
        "real_world_applications",
        "practical_examples",
        "solved_examples",
        "common_mistakes",
        "confused_concepts",
        "key_points",
        "related_concepts",
        "practice_questions",
        "revision_notes",
    ):
        assert key in guide_body["guide"]

    comp = client.post(f"/concepts/{cid}/complete")
    assert comp.status_code == 200
    assert comp.json()["completed"] is True
    assert comp.json()["learning_status"] == "completed"

    updated_graph = client.get(f"/documents/{doc_id}/graph").json()
    updated_node = next(n for n in updated_graph["nodes"] if n["id"] == cid)
    assert updated_node["completed"] is True
    assert updated_node["learning_status"] == "completed"

    # Answer 1 question and verify dashboard analytics reflect real DB records
    start = client.post("/quiz/start", json={"document_id": doc_id, "concept_id": cid, "total_questions": 1}).json()
    q = start["question"]
    ans = client.post(
        "/quiz/answer",
        json={"session_id": start["session_id"], "question_id": q["id"], "chosen_idx": 0, "time_taken_ms": 3500},
    )
    assert ans.status_code == 200

    dash = client.get(f"/dashboard?document_id={doc_id}").json()
    assert dash["total_attempts"] == 1
    assert len(dash["unit_performance"]) >= 1
    assert len(dash["difficulty_accuracy"]) >= 1
    assert dash["completion_percent"] > 0

