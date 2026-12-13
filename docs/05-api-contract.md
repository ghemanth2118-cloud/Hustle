# Hustle: API Contract

Base URL: `NEXT_PUBLIC_API_URL` (local: http://localhost:8000)
Format: JSON (except upload = multipart). All timestamps UTC ISO 8601.
Auth: none in MVP. Optional header `X-Student-Id` (default 1).
This document is the ONLY interface between frontend and backend agents.
Any change must be made here first, then in code.

## Error format (all endpoints)
```json
{ "error": { "code": "INVALID_FILE", "message": "Only PDF files are allowed." } }
```
| HTTP | code | When |
|---|---|---|
| 400 | INVALID_FILE | not a PDF, too large (>20 MB), or no extractable text |
| 404 | NOT_FOUND | unknown document, session, or concept |
| 409 | NOT_READY | document not in `ready` status yet |
| 422 | VALIDATION_ERROR | bad request body |
| 429 | RATE_LIMITED | LLM provider limit, retry later |
| 500 | INTERNAL_ERROR | unexpected failure |

## Shared enums
- `document.status`: `uploaded | extracting | questions_pending | ready | failed`
- `mastery.status`: `untested | red | yellow | green`

---

## 1. GET /health
Response 200: `{ "status": "ok" }`

## 2. POST /upload
Multipart form: `file` (PDF), `subject` (optional text).
Response 202:
```json
{ "document_id": 7, "status": "extracting" }
```

## 3. POST /demo/load
Loads the pre-seeded demo document.
Response 200:
```json
{ "document_id": 1, "status": "ready" }
```

## 4. GET /documents
Response 200:
```json
{ "documents": [
  { "id": 7, "title": "Kinematics.pdf", "subject": "Physics",
    "status": "ready", "concept_count": 14, "created_at": "2026-12-12T10:00:00Z" }
] }
```

## 5. GET /documents/{document_id}/status
Frontend polls every 2 seconds on the Processing screen.
Response 200:
```json
{ "document_id": 7, "status": "questions_pending",
  "step": "Preparing questions", "progress": 0.7, "error_message": null }
```
`step` values: "Reading PDF", "Finding concepts", "Mapping prerequisites",
"Preparing questions", "Ready".

## 6. GET /documents/{document_id}/graph
Used by Knowledge Map. Mastery included.
Response 200:
```json
{
  "document_id": 7,
  "nodes": [
    { "id": 1, "name": "Vectors", "description": "Quantities with magnitude and direction.",
      "mastery": 0.32, "status": "red", "attempts": 3,
      "prerequisite_ids": [] },
    { "id": 4, "name": "Projectile Motion", "description": "Motion under gravity in 2D.",
      "mastery": 0.5, "status": "untested", "attempts": 0,
      "prerequisite_ids": [1, 3] }
  ],
  "edges": [ { "from": 1, "to": 4 }, { "from": 3, "to": 4 } ]
}
```
`mastery` is 0 to 1. Edge `from` = prerequisite, `to` = advanced concept.

## 7. POST /quiz/start
Request:
```json
{ "document_id": 7, "concept_id": null, "total_questions": 10 }
```
`concept_id` set = practice only that concept (and its prerequisites if weak).
Response 200:
```json
{
  "session_id": 21,
  "progress": { "answered": 0, "total": 10 },
  "question": {
    "id": 55, "concept_id": 4, "concept_name": "Projectile Motion",
    "text": "A ball is thrown horizontally ...",
    "options": ["A", "B", "C", "D"], "difficulty": 2
  }
}
```
The response never includes `correct_idx`.
409 NOT_READY if the document is not ready.

## 8. POST /quiz/answer
Request:
```json
{ "session_id": 21, "question_id": 55, "chosen_idx": 1, "time_taken_ms": 18400 }
```
Response 200 (wrong answer with root cause found):
```json
{
  "is_correct": false,
  "correct_idx": 2,
  "explanation": "Horizontal and vertical motions are independent.",
  "misconception": "You treated horizontal velocity as changing due to gravity.",
  "mastery": { "concept_id": 4, "before": 0.50, "after": 0.30, "status": "red" },
  "root_cause": {
    "concept_id": 1, "name": "Vectors", "mastery": 0.32, "status": "red",
    "path": [
      { "id": 1, "name": "Vectors" },
      { "id": 3, "name": "Vector Components" },
      { "id": 4, "name": "Projectile Motion" }
    ]
  },
  "progress": { "answered": 4, "total": 10 },
  "finished": false,
  "next_question": {
    "id": 60, "concept_id": 1, "concept_name": "Vectors",
    "text": "...", "options": ["A", "B", "C", "D"], "difficulty": 1
  }
}
```
Rules:
- `misconception` and `root_cause` are `null` when answer is correct or no weak
  prerequisite exists.
- When `finished` is true, `next_question` is `null`.
- Answering the same question twice in one session returns 409 NOT_READY? No: returns 422 VALIDATION_ERROR.

## 9. GET /quiz/{session_id}/summary
Response 200:
```json
{
  "session_id": 21, "document_id": 7,
  "score": { "correct": 6, "total": 10 },
  "concepts_tested": 7,
  "newly_red": [ { "id": 1, "name": "Vectors", "mastery": 0.32 } ],
  "improved": [ { "id": 2, "name": "Units", "before": 0.5, "after": 0.7 } ]
}
```

## 10. GET /gaps/{document_id}
Response 200:
```json
{
  "document_id": 7,
  "gaps": [
    { "concept_id": 4, "name": "Projectile Motion", "mastery": 0.30, "status": "red",
      "root_cause": { "concept_id": 1, "name": "Vectors", "mastery": 0.32 },
      "mistake_type": "conceptual",
      "suggested_action": "Review Vectors first, then retry Projectile Motion." }
  ]
}
```
Empty `gaps` array = no weak concepts (frontend shows success state).
`root_cause` is `null` when the concept itself is the root problem.
`mistake_type` may be `null` in MVP.

## 11. GET /revision
Query: `document_id` (optional).
Response 200:
```json
{
  "today": [
    { "concept_id": 1, "name": "Vectors", "mastery": 0.32, "status": "red",
      "due_at": "2026-12-12T00:00:00Z", "reason": "Low mastery, root cause of 2 weak topics",
      "estimated_minutes": 20 }
  ],
  "upcoming": [
    { "concept_id": 2, "name": "Units", "due_at": "2026-12-15T00:00:00Z",
      "status": "yellow", "estimated_minutes": 10 }
  ]
}
```

## 12. POST /revision/{concept_id}/complete
Marks a concept reviewed; scheduler pushes `next_review` forward.
Response 200:
```json
{ "concept_id": 1, "next_review": "2026-12-15T00:00:00Z" }
```

## 13. GET /dashboard
Query: `document_id` (optional).
Response 200:
```json
{
  "readiness": { "value": 58, "label": "estimate" },
  "counts": { "green": 3, "yellow": 4, "red": 3, "untested": 4 },
  "streak_days": 2,
  "today_tasks": 3,
  "mastery_trend": [ { "date": "2026-12-10", "average": 0.41 }, { "date": "2026-12-11", "average": 0.52 } ],
  "recent_activity": [
    { "type": "quiz", "text": "Finished quiz: 6/10", "at": "2026-12-12T09:30:00Z" }
  ]
}
```
`readiness.value` is 0 to 100. UI must always show it with the word "estimate".

## Frontend usage map
| Screen | Endpoints |
|---|---|
| Upload | POST /upload, POST /demo/load |
| Processing | GET /documents/{id}/status |
| Knowledge Map | GET /documents/{id}/graph |
| Quiz + Diagnosis | POST /quiz/start, POST /quiz/answer, GET /quiz/{id}/summary |
| Gap Analysis | GET /gaps/{id} |
| Revision Planner | GET /revision, POST /revision/{concept_id}/complete |
| Dashboard | GET /dashboard, GET /documents |