# Hustle: Algorithms Spec

All logic here is deterministic code. The LLM never computes or changes mastery.
All constants live in ONE backend config file (`config.py`).

## 1. Constants
| Name | Value | Meaning |
|---|---|---|
| DEFAULT_MASTERY | 0.5 | starting score for every concept |
| GREEN_MIN | 0.7 | score >= 0.7 is green |
| RED_MAX | 0.4 | score < 0.4 is red |
| WEAK_THRESHOLD | 0.5 | tested concept with score < 0.5 counts as "weak" (root-cause logic) |
| K | 0.3 | mastery update step size |
| LOGISTIC_SCALE | 4 | steepness of expected-correctness curve |
| GUESS_FLOOR | 0.25 | 4-option MCQ guess probability |
| DIFFICULTY_TARGET | {1: 0.3, 2: 0.5, 3: 0.7} | difficulty on the mastery scale |
| QUIZ_LENGTH | 10 | default questions per session |
| MAX_PROBES | 4 | max root-cause probe questions per trace |

Note: colors (0.4 / 0.7) are for display. WEAK_THRESHOLD (0.5) is for root-cause
logic and only applies to concepts with attempts_count >= 1.

## 2. Mastery update (Elo-style with guess correction)
```
d = DIFFICULTY_TARGET[question.difficulty]
sigma = 1 / (1 + exp(-LOGISTIC_SCALE * (m - d)))
p_correct = GUESS_FLOOR + (1 - GUESS_FLOOR) * sigma
actual = 1 if correct else 0
m_new = clamp(m + K * (actual - p_correct), 0, 1)
```
Why: a correct answer on a question we expected the student to get right
gives little credit; a wrong answer on an easy question hurts more. The guess
floor stops lucky guesses from inflating mastery.

Rules:
- Only the question's own concept is updated. Prerequisites are NEVER changed
  directly by a descendant's answer (root-cause traversal handles that).
- Update attempts_count += 1; correct_streak += 1 if correct else reset to 0.
- Store mastery_before and mastery_after in attempts.

Worked examples (use as unit tests, tolerance 0.001):
| m | difficulty | result | p_correct | m_new |
|---|---|---|---|---|
| 0.50 | 2 (d=0.5) | correct | 0.625 | 0.6125 |
| 0.50 | 2 (d=0.5) | wrong | 0.625 | 0.3125 |
| 0.32 | 1 (d=0.3) | correct | 0.640 | 0.428 |
| 0.32 | 1 (d=0.3) | wrong | 0.640 | 0.128 |
| 0.50 | 1 (d=0.3) | wrong | 0.7675 | 0.2698 |

## 3. Graph rules
- Edge A -> B means A is a prerequisite of B.
- ancestors(C) = all concepts that can reach C (networkx.ancestors).
- depth(C) = length of the longest path from any root (no prerequisites) to C.
- Graph must be acyclic. If a cycle is found at build time, drop the edge
  closing the cycle (see doc 07 validation).

## 4. Root-cause detection
A concept is:
- weak: attempts_count >= 1 and score < WEAK_THRESHOLD
- unknown: attempts_count = 0 (untested)
- ok: attempts_count >= 1 and score >= WEAK_THRESHOLD

```
find_root_cause(target):
    weak_anc = [a in ancestors(target) if a is weak]
    if weak_anc is empty: return None
    # deepest weak ancestors = weak ancestors that have no weak ancestor of their own
    candidates = [a in weak_anc if no weak concept in ancestors(a)]
    root = candidate with lowest score (tie: lowest id)
    path = shortest path root -> target (networkx.shortest_path)
    return root, path
```
Root cause is "confirmed" when root has no unknown ancestors (or no ancestors at all).
If root_cause is None and the target has no unknown ancestors, the target
concept itself is the problem (API returns root_cause = null).

## 5. Trace mode (how a failure becomes a root cause)
Session state: `trace_target_concept_id` (nullable), `probe_count`.

1. Student answers wrong on concept T and no trace is active:
   set trace_target = T, probe_count = 0.
2. Compute find_root_cause(trace_target). Return it in the API as root_cause
   (current best candidate; null if none yet).
3. Choose next probe:
   - candidate = root if exists else trace_target
   - unknown ancestors of candidate that are DIRECT prerequisites first,
     otherwise nearest unknown ancestor (BFS distance).
   - tie-break: higher concept weight, then lower id.
   - ask a difficulty-1 question on that concept; probe_count += 1.
4. After the probe is answered, update mastery, recompute find_root_cause, repeat.
5. End the trace (trace_target = null) when ANY of:
   - the root cause is confirmed
   - no unknown ancestors remain for the candidate or target
   - probe_count >= MAX_PROBES
   - the student answers the trace_target correctly
6. After the trace ends, ask one easier question on the root cause (if any) or on
   the target (if the target itself is the problem), then resume normal selection.

## 6. Adaptive question selection
Used whenever no trace is active. Each step:

**First question:** pick the unknown concept with depth closest to the median
depth (tie: higher weight). Rationale: failing it lets us trace down, passing
it lets us skip foundations.

**Next concept after a correct answer:**
- If the concept's score >= GREEN_MIN: move to the best unknown concept whose
  prerequisites are all ok, preferring higher depth. If none, the weakest concept.
- Else: ask another question on the same concept at the same difficulty (max 3
  consecutive questions on one concept).

**Question difficulty for a concept (by current score m):**
m < 0.4 -> 1, 0.4 <= m < 0.7 -> 2, m >= 0.7 -> 3.
After a wrong answer without trace: difficulty = max(1, previous - 1).

**Question choice:** choose an unseen question (not used earlier in this session)
for the concept at the target difficulty; fallback to nearest difficulty; if the
concept has no unseen question, pick another concept.

**Session end:** answered_count == total_questions, or no unseen questions remain.
When `concept_id` is given in /quiz/start, only that concept is practiced; if it
has weak or unknown prerequisites, trace mode starts after the first wrong answer.

## 7. Revision schedule (SM-2 lite)
Computed after every attempt for that concept, and on revision completion.
```
if score < 0.4:      interval_days = 1
elif score < 0.7:    interval_days = 3
else:                interval_days = min(30, 7 * 2^(max(correct_streak,1) - 1))
next_review = now + interval_days
```
Untested concepts have no next_review (not scheduled).

Revision completion (`POST /revision/{concept_id}/complete`):
last_reviewed = now; next_review = now + (1 day if red, 3 if yellow, 7 if green).
It does not change the score (only quizzes change scores).

Today's tasks = concepts with next_review <= end of today, sorted by:
1. root-cause concepts (blocking more weak concepts) first
2. lowest score
3. lowest id
`reason` text is generated by code, e.g. "Low mastery, root cause of 2 weak topics".
`estimated_minutes`: red 20, yellow 10, green 5.
Upcoming = next 7 days, same fields.

## 8. Readiness estimate
```
readiness = 100 * sum(weight_i * m_i) / sum(weight_i)   # untested counts m_i = 0
coverage  = tested_concepts / total_concepts
```
- Always labeled "estimate" in UI, always shown with coverage
  ("based on 7 of 12 concepts").
- Example: 4 concepts, equal weights, scores 0.8, 0.6, 0.3, untested
  -> (0.8 + 0.6 + 0.3 + 0) / 4 = 0.425 -> 43, coverage 3 of 4.

## 9. Other computed values
- Gap list: concepts with status red, or weak (score < 0.5 and attempts >= 1).
  For each, root cause = find_root_cause(concept); suggested_action text from a
  template: "Review {root} first, then retry {concept}." or
  "Review {concept} and retry easier questions." when no root cause.
- Mistake type (P1, heuristic): time_taken_ms < 3000 and wrong -> "careless";
  wrong with a misconception -> "conceptual"; otherwise null.
- Streak days: consecutive calendar days (UTC) with at least one attempt or
  revision completion.
- Mastery trend: per day, average of mastery_after values of that day's attempts.

## 10. Worked end-to-end scenario (demo + integration test)
Graph: Vectors(1) -> Vector Components(3) -> Projectile Motion(4);
Kinematics Equations(5) -> Projectile Motion(4). All untested (0.5).

1. Q1 on Projectile Motion (difficulty 2), student answers WRONG.
   m: 0.5 -> 0.3125 (red). Trace starts, target = 4. Ancestors 1, 3, 5 are
   unknown, so root_cause = null. Probe nearest unknown direct prerequisite:
   Vector Components (3), difficulty 1.
2. Q2 on Vector Components, WRONG. m: 0.5 -> 0.2698 (weak).
   find_root_cause(4) -> weak ancestors {3}; candidate root = 3.
   API root_cause = 3, path [3, 4]. Root 3 has unknown ancestor 1 -> not confirmed.
   Probe Vectors (1), difficulty 1.
3. Q3 on Vectors, WRONG. m: 0.5 -> 0.2698.
   Weak ancestors {1, 3}; deepest weak (no weak ancestor) = 1.
   root_cause = Vectors, path [1, 3, 4]. Root has no ancestors -> CONFIRMED.
   Trace ends. Kinematics Equations (5) stays untested.
4. Next: easier question on Vectors (root cause), then resume normal selection.
5. Gap Analysis shows: Projectile Motion (red) <- root cause Vectors.
   Revision plan puts Vectors first (root cause of 2 weak topics).

Alternate: if Q3 were CORRECT, Vectors becomes ok, root cause stays
Vector Components (confirmed because its only ancestor is ok).

## 11. Required unit tests (QA agent)
- the 5 mastery examples in section 2
- status thresholds at exact boundaries 0.4 and 0.7
- find_root_cause on: no weak ancestors, single weak, chain of weak,
  diamond graph (two weak parents), weak concept with weak ancestor
- trace termination (confirmed, probe cap, target answered correctly)
- adaptive: never repeats a question, never > 3 consecutive on one concept
- scheduler intervals at score 0.39, 0.4, 0.69, 0.7 and streak 1, 2, 5
- readiness example in section 8
- the full scenario in section 10