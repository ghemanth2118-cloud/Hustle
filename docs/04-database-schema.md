# Hustle: Database Schema

Database: SQLite for MVP via SQLAlchemy (portable to Postgres later).
All ids are integers (auto-increment). All timestamps are UTC ISO 8601.

## 1. Tables

### students
| Column | Type | Notes |
|---|---|---|
| id | int PK | MVP uses one demo student (id = 1) |
| name | text | |
| created_at | datetime | |

### documents
| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| student_id | int FK -> students.id | |
| title | text | file name or user-given title |
| subject | text, nullable | optional |
| status | text | enum: uploaded, extracting, questions_pending, ready, failed |
| error_message | text, nullable | set when status = failed |
| raw_text | text | extracted PDF text |
| page_count | int | |
| is_demo | bool | true for seeded demo document |
| created_at | datetime | |

### concepts
| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| document_id | int FK -> documents.id | |
| name | text | unique within a document |
| description | text | one line |
| source_page | int, nullable | page where it appears |
| weight | float | exam importance, default 1.0 |
| order_index | int | rough chapter order, for display |

### edges (prerequisite graph)
| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| document_id | int FK | |
| from_concept_id | int FK -> concepts.id | the PREREQUISITE |
| to_concept_id | int FK -> concepts.id | the ADVANCED concept |

Meaning: edge A -> B means "A must be understood before B".
Constraints: no self-loops, no duplicate pairs, graph must be acyclic (validated in code).

### questions
| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| concept_id | int FK | |
| text | text | |
| options | JSON | array of exactly 4 strings |
| correct_idx | int | 0 to 3 |
| difficulty | int | 1 = easy, 2 = medium, 3 = hard |
| misconceptions | JSON | map of wrong option index -> misconception text |
| explanation | text | why the correct answer is right |

### quiz_sessions
| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| student_id | int FK | |
| document_id | int FK | |
| focus_concept_id | int FK, nullable | set when practicing one concept |
| trace_target_concept_id | int FK -> concepts.id, nullable | active root-cause trace target |
| probe_count | int | default 0 |
| status | text | enum: active, finished |
| total_questions | int | default 10 |
| answered_count | int | |
| started_at | datetime | |
| finished_at | datetime, nullable | |

### attempts
| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| session_id | int FK -> quiz_sessions.id | |
| student_id | int FK | |
| question_id | int FK | |
| concept_id | int FK | denormalized for fast queries |
| chosen_idx | int | 0 to 3 |
| is_correct | bool | |
| time_taken_ms | int | |
| mastery_before | float | |
| mastery_after | float | |
| mistake_type | text, nullable | P1: conceptual, calculation, careless, misread |
| created_at | datetime | |

### mastery
| Column | Type | Notes |
|---|---|---|
| student_id | int FK | composite PK with concept_id |
| concept_id | int FK | |
| score | float | 0.0 to 1.0, default 0.5 |
| attempts_count | int | 0 means untested (grey) |
| correct_streak | int | used by scheduler |
| last_reviewed | datetime, nullable | |
| next_review | datetime, nullable | |

## 2. Mastery status (derived, not stored)
| Condition | Status |
|---|---|
| attempts_count = 0 | untested (grey) |
| score < 0.4 | red |
| 0.4 <= score < 0.7 | yellow |
| score >= 0.7 | green |
Thresholds live in ONE config constant in the backend.

## 3. Relationships
```
students 1--n documents 1--n concepts 1--n questions
documents 1--n edges (concept -> concept)
students 1--n quiz_sessions 1--n attempts
students n--n concepts via mastery
```

## 4. Indexes
- concepts(document_id)
- edges(document_id), edges(from_concept_id), edges(to_concept_id)
- questions(concept_id)
- attempts(student_id, concept_id), attempts(session_id)
- mastery(student_id, next_review)

## 5. Integrity rules
- Deleting a document cascades to its concepts, edges, questions, and related mastery rows.
- Every edge's two concepts must belong to the same document.
- Each question must have exactly 4 options and a valid correct_idx.
- Mastery rows are created lazily at first quiz or when the graph is built.

## 6. Seed data
`/backend/seed/` contains one demo document with:
- 12 to 15 concepts and the manual ground-truth prerequisite edges
- at least 3 questions per concept (difficulties 1 to 3) with misconceptions
- 2 prepared "student scenarios" (weak in prerequisite X) for the demo
Loaded via `POST /demo/load`.

## 7. Change log
- **2026-12-12 (Tasks 6–7 amendment):** Added `trace_target_concept_id` (int FK -> `concepts.id`, nullable) and `probe_count` (int, default 0) to `quiz_sessions` to persist root-cause trace state per `06-algorithms.md`.