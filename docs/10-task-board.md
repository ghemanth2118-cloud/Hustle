# Hustle: Task Board

## 1. Working rules
- ONE task at a time per agent. An agent never starts a task that was not assigned.
- Two agents may run in parallel ONLY if their tasks touch different files/folders.
- Every task = one git branch `task/T07-mastery`. A human reviews the diff and
  runs the tests before merging to `main`.
- A task is DONE only when: code works, tests pass, matches the docs in
  /docs, no secrets in code or logs, and the agent has posted a completion report.
- If a doc is unclear or contradicts another doc, the agent stops and writes the
  question to /docs/00-open-questions.md. It does not guess.
- Priority: finish ALL P0 first. P1 only after Gate G3 passes.

## 2. People and agents
| Role | Who |
|---|---|
| Member A | Backend lead: runs backend + AI agents, reviews backend merges |
| Member B | Frontend lead: Stitch design, runs frontend agent, reviews frontend merges |
| Others (later) | QA, pitch/demo video, seed content, ground-truth map |

## 3. Timeline (48 hours)
| Hours | Phase |
|---|---|
| 0-4 | Phase 0: setup |
| 4-20 | Phase 1-2: backend core, algorithms, LLM pipeline |
| 8-24 | Phase 4 (parallel, on mock API): frontend screens |
| 20-30 | Phase 3: API endpoints and Gate G2 |
| 30-38 | Phase 5: integration, E2E, prompt tuning |
| 38-45 | Phase 6: polish, deploy |
| 45-48 | Demo rehearsal, backup video, submission |

## 4. Tasks

### Phase 0: Setup
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T01 | Backend skeleton | Backend agent | docs 1-5 | P0 | FastAPI runs; `GET /health` returns `{"status":"ok"}`; config loaded from `.env`; CORS limited to `FRONTEND_ORIGIN`; `requirements.txt` pinned |
| T02 | Frontend skeleton | Frontend agent | docs 1-5 | P0 | Next.js + TypeScript + Tailwind runs; routes from doc 02 exist as empty pages; typed API client reads `NEXT_PUBLIC_API_URL` |
| T03 | Mock API layer | Frontend agent | T02 | P0 | Every endpoint in doc 05 has a fixture copied from the contract examples; env flag `NEXT_PUBLIC_USE_MOCK=true` switches client to fixtures |
| T04 | Demo content prep (human) | Members | none | P0 | 1 text-based PDF chapter chosen; manual ground-truth map of 12-15 concepts + prerequisite edges written in `/tests/ground-truth.json` |

### Phase 1: Backend core
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T05 | DB models + config | Backend agent | T01 | P0 | All tables from doc 04 (incl. amendment); `config.py` holds every constant from doc 06 sec 1; demo student id=1 created on startup |
| T06 | PDF parser | Backend agent | T01 | P0 | Returns text with `[Page N]` markers; rejects <500 chars with INVALID_FILE; strips control chars; tests with a normal and an empty PDF |
| T07 | mastery.py | Backend agent | T05 | P0 | Update, status, readiness exactly per doc 06; all worked examples pass |
| T08 | graph.py | Backend agent | T05 | P0 | ancestors, depth, cycle removal, find_root_cause, path; tests incl. diamond and chain cases |
| T09 | adaptive.py + trace mode | Backend agent | T07, T08 | P0 | Section 5-6 of doc 06 implemented; scenario of doc 06 sec 10 passes as a unit test |
| T10 | scheduler.py | Backend agent | T07 | P1 | Intervals and today/upcoming lists per doc 06 sec 7; boundary tests pass |

### Phase 2: LLM pipeline
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T11 | llm.py client | AI agent | T05 | P0 | Gemini primary + OpenRouter fallback; JSON validation; retry with error feedback; backoff on 429; cache by hash; prompts loaded from `/backend/prompts` with version; tested with mocked responses; no keys in logs |
| T12 | Concept extraction pipeline | AI agent | T06, T11 | P0 | Prompt A/B flow; validation + cycle removal per doc 07 sec 7; saves concepts and edges; status steps updated |
| T13 | Question generation pipeline | AI agent | T12 | P0 | Prompt C per concept, 3 in parallel; validation; saved; failed concept handled per doc 07 sec 8 |
| T14 | Seed + demo load | Backend agent | T04, T05 | P0 | `/backend/seed` has the demo document, ground-truth edges, 3+ questions per concept with misconceptions; `POST /demo/load` works offline |

### Phase 3: API
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T15 | Document endpoints | Backend agent | T12, T14 | P0 | `POST /upload`, `GET /documents`, `/documents/{id}/status`, `/documents/{id}/graph` return exactly the doc 05 shapes |
| T16 | Quiz endpoints | Backend agent | T09, T15 | P0 | `/quiz/start`, `/quiz/answer`, `/quiz/{id}/summary` per doc 05; never leaks `correct_idx` before answering; duplicate answer returns 422 |
| T17 | Gaps, revision, dashboard | Backend agent | T10, T16 | P1 | `/gaps/{id}`, `/revision`, `/revision/{id}/complete`, `/dashboard` per doc 05 |
| G2 | **Gate G2** | Member A | T15-T17 | P0 | Full demo scenario (doc 06 sec 10) runs via curl/HTTP tests against the seed document; QA test suite green |

### Phase 4: Frontend (runs in parallel on mock API)
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T18 | Design tokens + layout | Frontend agent | T02, doc 08 | P0 | Tailwind theme from design system; navbar; dark mode; mastery colors + icons (color-blind safe) |
| T19 | Upload + Processing | Frontend agent | T03, T18 | P0 | Drag-drop, validation messages, demo-load button, polling every 2 s, auto-redirect, error + retry |
| T20 | Knowledge Map | Frontend agent | T03, T18 | P0 | React Flow graph from `/graph`; colors by status; side panel; zoom/pan; hover highlights prerequisite chain; "Start Quiz" and "Practice this concept" |
| T21 | Quiz + Diagnosis | Frontend agent | T03, T18 | P0 | One question at a time; progress bar; diagnosis panel with misconception, root cause, graph path; finish -> summary |
| T22 | Gaps, Revision, Dashboard | Frontend agent | T03, T18 | P1 | Three screens per doc 02; readiness always shown with "estimate" and coverage |
| T23 | All states + responsive | Frontend agent | T19-T22 | P0 | Loading skeleton, empty, error, success on every screen; works at 360, 768, 1280 px |
| G3 | **Gate G3** | Member B | T19-T23 | P0 | Whole flow works end to end on MOCK data without console errors |

### Phase 5: Integration
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T24 | Connect frontend to real API | Frontend agent | G2, G3 | P0 | Mock flag off; all contract mismatches fixed (fix the code, or change doc 05 first by agreement) |
| T25 | E2E scenarios | QA agent | T24 | P0 | All scenarios in doc 11 sec 4 pass; bug list in `/tests/bugs.md` |
| T26 | LLM quality eval + prompt tuning | AI agent + Member A | T12, T13, T04 | P0 | Edge precision >= 80% vs ground truth (doc 07 sec 11); results in `/tests/llm-eval.md` |
| G4 | **Gate G4** | Both members | T25, T26 | P0 | Demo script runs 3 times in a row with no failure |

### Phase 6: Polish and ship
| ID | Task | Owner | Depends on | Pri | Acceptance criteria |
|---|---|---|---|---|---|
| T27 | Landing page + animations | Frontend agent | G4 | P1 | Landing per doc 02; node recolor animation after quiz; diagnosis path animation; respects reduced-motion |
| T28 | Performance + accessibility | Frontend agent | G4 | P1 | Lighthouse performance and accessibility >= 90 on key pages; keyboard navigable quiz |
| T29 | Deploy | Member A | G4 | P0 | Frontend on Vercel, backend on Render/Railway; env vars set on hosts (not in repo); backend cold-start handled (warm-up ping); demo works on the public URL |
| T30 | README | Docs agent | G4 | P0 | Setup steps, env var names, architecture summary, how to run tests, demo instructions; no secrets |
| T31 | Demo rehearsal + backup video + slides | Both members | T29 | P0 | Doc 11 sections 5-8 completed; 60-90 s backup video recorded |

## 5. Cut line (if behind schedule)
At hour 30, if Gate G2 is not passed: cut T10, T17 (use simple dashboard), T27, T28.
Never cut: T07-T09, T12-T16, T20, T21, T25, T29, T31. The killer demo needs only these.

## 6. Prompt template for every build task
```
You are the {Backend|AI|Frontend|QA|Docs} Agent for the project "Hustle".
Read /AGENTS.md and the docs listed below before writing anything.

TASK: {ID} {name}
READ: {doc numbers and sections}
EDIT ONLY: {folders/files}
DO:
- {what to build, taken from this board}
ACCEPTANCE CRITERIA:
- {copy from this board}
TESTS: write or update tests for this task and run them.
RULES:
- No secrets in code or logs. Read keys from .env only.
- If a doc is unclear or conflicts, write the question to
  /docs/00-open-questions.md and stop that part. Do not guess.
- Do not start any other task. Do not edit files outside the allowed list.
REPORT when done: files changed, tests run + results, anything unresolved.
```

## 7. Completion report format (agent must reply with)
```
Task: T07
Files changed: ...
Tests: 12 passed, 0 failed
Matches docs: yes / no (details)
Open questions: ...
Known limitations: ...
```