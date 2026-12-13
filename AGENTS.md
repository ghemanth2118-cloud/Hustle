# Agent rules

These rules apply to every future agent on Hustle.

- Never print, log, commit, or hardcode API keys; read them from `.env` only.
- API keys are used in the backend only, never in frontend code.
- Backend agent edits only `/backend`; frontend agent only `/frontend`; QA agent only `/tests`; docs agent only `/docs`.
- The LLM generates content; our code decides mastery, graph traversal, adaptive selection and scheduling.
- Do not start any task not explicitly assigned.

## Task workflow

- Follow `/docs/10-task-board.md`.
- Work on **one task at a time** (never start an unassigned task).
- Use **one branch per task** (e.g., `task/T07-mastery`).
- When done, reply using the completion report format from Section 7 of `/docs/10-task-board.md`:

```
Task: T07
Files changed: ...
Tests: 12 passed, 0 failed
Matches docs: yes / no (details)
Open questions: ...
Known limitations: ...
```
