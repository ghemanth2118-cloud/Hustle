# PRD: Hustle, AI Knowledge Map for Students

## 1. Problem
Students study entire chapters without knowing which concepts they actually
understand. When they fail an advanced topic, they don't know the real cause:
usually a missing prerequisite from an earlier chapter.

## 2. Vision
Most tools tell you WHAT you got wrong. Hustle tells you WHY, by finding the
missing foundation underneath, and builds a personalized path to fix it.

## 3. Target users
- Primary: school (Class 11/12) and first-year college students preparing for exams.
- Secondary (post-MVP): teachers who want class-level gap insights.

## 4. Goals (MVP)
1. Student uploads a study PDF and gets a concept map with prerequisites.
2. Student takes an adaptive quiz that measures understanding per concept.
3. System finds the ROOT-CAUSE weak prerequisite behind a failed topic.
4. Dashboard shows mastery per concept (green/yellow/red), a readiness
   estimate, and a revision schedule.

## 5. Non-goals (MVP)
- Scanned/handwritten PDF support (OCR)
- Teacher/class dashboard
- Mobile native apps
- Multi-language UI (planned later: Telugu/Hindi)
- Claiming accurate exam "prediction" (we show a readiness ESTIMATE only)

## 6. Core principle
LLM generates content (concepts, questions, explanations).
Our code makes decisions (mastery update, graph traversal, adaptive
selection, scheduling). LLM never decides the mastery number.

## 7. Features and priority
| Priority | Feature |
|---|---|
| P0 | PDF upload + text extraction |
| P0 | Concept + prerequisite graph extraction (10-20 nodes) |
| P0 | Question generation with misconception-mapped distractors |
| P0 | Adaptive quiz (8-10 questions) |
| P0 | Mastery tracking per concept (Elo-style) |
| P0 | Root-cause prerequisite detection (killer feature) |
| P0 | Knowledge map dashboard (color-coded) |
| P1 | Mistake diagnosis (misconception shown after wrong answer) |
| P1 | Revision schedule (SM-2 lite) |
| P1 | Readiness estimate (weighted mastery) |
| P2 | Explanations in simple language per concept |
| P2 | Export/share progress |

## 8. User stories
- As a student, I upload my chapter PDF so I can see what concepts it contains.
- As a student, I take a short quiz so I know which concepts I truly understand.
- As a student, when I fail a topic, I see which earlier concept is the real
  problem so I stop wasting time on the wrong thing.
- As a student, I get a revision plan so I know what to study today.

## 9. Core user flow
Upload PDF -> Processing -> Knowledge map -> Quiz -> Diagnosis (root cause)
-> Updated map -> Revision plan

## 10. Success metrics (demo-level)
- PDF to graph in under 60 seconds
- Graph prerequisite accuracy: at least 80% match vs our manual ground-truth map
- Full demo flow completes without errors, 3 times in a row
- Root-cause step works live for at least 2 different failure scenarios

## 11. Constraints
- 48-hour build, currently 2 active members (team of 5)
- Demo on ONE subject and ONE chapter (text-based PDF)
- Free-tier LLM rate limits: cache LLM outputs, seed demo data as backup

## 12. Risks and mitigations
| Risk | Mitigation |
|---|---|
| LLM prerequisite graph is noisy | Restrict prerequisites to concepts found in the same PDF; validate JSON; compare with manual map |
| LLM invalid JSON | Retry + schema validation + fallback |
| API rate limit or outage during demo | Pre-generated seed data + fallback model |
| Scope creep | Build only P0 first; P1 only after P0 is stable |

## 13. Team roles (current 2 members)
- Member A: backend, algorithms, LLM prompts
- Member B: frontend, Stitch design, integration
- Remaining 3 (later): QA/testing, pitch deck and demo video, content/seed data

## 14. Definition of done
- All P0 features work end to end on the demo PDF
- Demo script rehearsed, backup video recorded
- README with setup steps; no secrets in repo