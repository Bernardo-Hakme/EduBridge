# SecondChance adaptive engine

Implementation: `backend/app/engine/graph.py`, `adaptive.py`, `planner.py`.
Rule sets: **v1** (`1.0.0`, described in "Rules" below) and **v2**
(`2.1.0`, the default for new sessions, see "Engine v2"). `2.0.0` is kept
only to replay sessions started with it. `ENGINE_RULES=v1|v2`
selects the set for new sessions; every session stores its version and is
always replayed with the same rules. Tests:
`backend/tests/test_engine.py`.

The engine looks for the root-cause gap, not a score. It works on the 23
active skills of `backend/data/skills.json` and is pure: a `DiagnosticRun` is
rebuilt from the stored answers on every request, so the same answers always
give the same states and the same next question.

## Skill states

| State | Meaning | Source |
|---|---|---|
| `unknown` | No decision yet (also a keystone with only one item when the run stops). | – |
| `mastered` | Tested and passed. | `tested` |
| `gap` | Tested and failed. | `tested` |
| `inferred_mastered` | Not tested; a mastered keystone above it implies it. | `inferred` |
| `blocked` | Not tested; a prerequisite is a gap, so testing it now tells us little. | `inferred` |

The API enum in `backend/app/schemas.py` uses the same spellings.

## Rules

1. **Graph helpers.** Topological order (file order breaks ties), direct and
   transitive prerequisites and dependents, and depth per skill = length of
   the longest prerequisite chain below it (`N01` has depth 0, `R02` depth 8).
2. **Start.** `start_band = max(1, age_band - 1)`. The first probe is the
   active keystone with the median depth in the start band: keystones are
   sorted by (depth, topological order) and the lower median is taken. If the
   start band has no active keystone, the next lower band is used. With the
   current content: age band 1 or 2 starts at `N04`, 3 at `F02`, 4 and 5 at
   `F05` (bands 4-5 have no active skills yet).
   Skills up to the learner's **age band** are in scope; higher bands are never
   tested.
3. **Evidence per skill.** Items are never repeated within a session (same
   stem and options count as a repeat, whatever the ID). Static items come
   first, language-light first, then anchors, then easier; generated items
   follow.
   - Non-keystone: one item decides it (confidence 0.6).
   - Keystone: two items. 2/2 = `mastered` (0.9), 0/2 = `gap` (0.9).
     1/2 = serve a third item if one is available; the majority of the three
     decides (0.7). If no third item exists, or the budget is used up, 1/2 is a
     `gap` with confidence 0.5.
   - A 3-option item can be guessed right one time in three, so one result
     is never final for a keystone.
4. **Propagation.** A mastered keystone makes every untested transitive
   prerequisite `inferred_mastered` (source `inferred`, confidence of the
   keystone). A mastered non-keystone infers nothing. A gap makes every
   untested dependent `blocked`. Inference never overrides tested evidence.
   After a gap, its unknown prerequisites are probed **deepest first** (highest
   depth, i.e. the prerequisite closest to the failed skill; ties: keystones
   first, then topological order). A mastered keystone there settles its whole
   subtree in two questions.
5. **Fluency items are untimed.** `response_ms` is stored on the answer row
   but the engine has no input for it.
6. **Next skill and stopping.** In order: finish the current keystone; probe
   gap prerequisites (rule 4); otherwise test the remaining unknown in-scope
   skills, keystones first, deepest first. Stop when no unknown in-scope skill
   remains or after `ENGINE_MAX_QUESTIONS` answers (default 24).
7. **Root causes** are gaps whose direct prerequisites are all `mastered` or
   `inferred_mastered`. If the run stopped early, unknown prerequisites of
   gaps are listed as `unverified`.
8. **Planner.** Root causes first, then the other gaps in topological order,
   so every prerequisite gap comes before its dependents. Each step has a
   reason (`root_cause`, `blocked_by` with the gap skills below it, or
   `unverified_prerequisites`), the misconceptions observed on that skill with
   their descriptions, verified resources in the UI language with English
   fallback (85 signed-off entries: one per skill, audience and language), and a suggested
   practice count. The practice counts (6 for a root cause, 4 otherwise) are a
   placeholder heuristic, not an evidence-based dosage.
9. **Stored result** (`TestSession.result_json`): `root_causes`, ordered
   `gaps` with reasons, `blocked`, `unverified`, `misconception_counts` (also
   per skill), `language_flags`, `skill_states`, `questions_asked`,
   `stopped_reason`, `content_version`, `engine_version`, `is_simulated`.

`language_flags` lists verbal/non-verbal item pairs where the non-verbal item
was right and the verbal twin wrong: a hint that reading, not maths, is the
barrier.

## Worked example

Fictional, scripted learner in age band 3 (start band 2). They have mastered
`N01`-`N05`, `N07`-`N09`, `A01` and `P01`, but not division (`N06`) or anything
that depends on it. When wrong they choose a distractor tagged with a
misconception. This trace is the actual engine output (session key
`worked-example`); generated item IDs depend on that key.

| # | Item | Skill | Answer | State changes after this answer |
|---|---|---|---|---|
| 1 | `Q-F02` | F02 | wrong (BIGGER_DENOM_BIGGER_FRAC) | (keystone needs a second item) |
| 2 | `G-F02-686131724` | F02 | wrong (BIGGER_DENOM_BIGGER_FRAC) | F02 gap; F03, F04, F05, F06, F07, F08, R01, R02 blocked |
| 3 | `Q-F01` | F01 | wrong (PART_TO_PART_FRACTION) | F01 gap |
| 4 | `Q-N06` | N06 | wrong (OPERATION_CONFUSION) | (keystone needs a second item) |
| 5 | `G-N06-1968047484` | N06 | wrong (OPERATION_CONFUSION) | N06 gap; N10, N14 blocked |
| 6 | `Q-N05` | N05 | correct | (keystone needs a second item) |
| 7 | `G-N05-1446667584` | N05 | correct | N05 mastered; N01, N03 inferred_mastered |
| 8 | `Q-N04` | N04 | correct | (keystone needs a second item) |
| 9 | `G-N04-256989606` | N04 | correct | N04 mastered; N02 inferred_mastered |
| 10 | `Q-A01` | A01 | correct | (keystone needs a second item) |
| 11 | `G-A01-1283022917` | A01 | correct | A01 mastered |
| 12 | `Q-P01n` | P01 | correct | (keystone needs a second item) |
| 13 | `Q-P01v` | P01 | correct | P01 mastered |
| 14 | `Q-N08` | N08 | correct | N08 mastered |
| 15 | `Q-N09` | N09 | correct | N09 mastered |
| 16 | `Q-N07` | N07 | correct | N07 mastered |

Walk-through:

- Steps 1-2: the first probe `F02` (median-depth keystone of band 2) fails
  twice, so it is a gap and its dependents are blocked.
- Step 3: the deepest unknown prerequisite of `F02` is `F01` (depth 4). It is a
  non-keystone, so one wrong answer makes it a gap.
- Steps 4-7: next deepest is `N06` (depth 3): gap. Then `N05` (depth 2):
  mastered, which infers `N03` and `N01`. Every prerequisite of the gaps is now
  known.
- Steps 8-16: the remaining unknown in-scope skills are tested, keystones
  first. `N04` mastered infers `N02`. The non-verbal `P01` item is served
  before its verbal twin.
- Result: 16 questions, stopped because nothing in scope is unknown.
  Root cause `N06` (its prerequisite `N05` is mastered). Plan: `N06` (root
  cause), then `F01` (blocked by `N06`), then `F02` (blocked by `N06`, `F01`).
  Blocked: `N10`, `N14`, `F03`-`F08`, `R01`, `R02`.

## Simulation (SIMULATED, not results with children)

`python -m app.sim --n 500 --seed 1` runs the real engine against synthetic
learners (model in `backend/app/sim.py`: age band uniform 1-5, ability uniform
in [0.5, 1.0], mastery set closed under prerequisites, guess rate 1/3 on
unmastered and slip rate 10% on mastered skills). Output, unedited:

```text
SIMULATED, not results with children
learners: 500 (seed 1, max_questions 24, guess rate 0.333, slip rate 0.10, ability ~ U(0.5, 1.0))
questions asked: mean 17.44, p90 24, max 24
runs stopped by max_questions: 17.8%
root-cause precision: 0.279 (1321 predicted)
root-cause recall: 0.483 (762 true frontier skills; 57 learners had none in scope)
misdiagnosed in-scope skills per learner: mean 3.48
undecided (unknown) in-scope skills per learner: mean 0.27
SIMULATED, not results with children
```

The thresholds were not tuned to improve these numbers. To see where the
errors come from, the same 500 learners were rerun with the noise switched
off (`--guess-rate` / `--slip-rate`, for sensitivity checks only):

| Guess rate | Slip rate | Mean questions | Precision | Recall | Misdiagnosed per learner |
|---|---|---|---|---|---|
| 1/3 | 0.10 | 17.44 | 0.279 | 0.483 | 3.48 |
| 1/3 | 0 | 17.15 | 0.318 | 0.505 | 3.14 |
| 0 | 0.10 | 15.76 | 0.844 | 0.940 | 0.37 |
| 0 | 0 | 15.43 | 1.000 | 0.984 | 0.00 |

Reading: with no noise the rules recover the true frontier (recall below 1
only where the 24-question budget ran out). Most of the error comes from
**guessing**: a one-item decision on a non-keystone accepts a lucky guess on a
3-option item as mastery one time in three, and the engine then reports a
root cause above the real one. The slip rate costs much less. Whether to
change the evidence rule (for example two items for every skill, or
four-option items) is a design decision for the team; it has not been made
here.

## Engine v2 (`2.1.0`)

Goal: find the root cause more reliably, especially for older learners with
long prerequisite chains, without asking everything. Changes to v1:

1. **Two items for every skill.** 2/2 mastered (0.9), 0/2 gap (0.9), 1/2 a
   third item and the majority decides (0.7). Every active skill now has a
   generator, so a second item always exists (if not, one item decides, 0.6).
2. **Any mastered skill infers its prerequisites**, not only keystones.
3. **Halving instead of stepping down.** Among the candidate skills, the
   engine picks the one whose answer settles the most candidates in the worse
   case: mastered settles it and its candidate prerequisites, a gap settles it
   and its candidate dependents (they become blocked). On a chain this tests
   the middle first. The same rule orders the remaining in-scope skills.
4. **"Secure up to here".** Results report, per strand, the highest secure
   skill and the first gap (`secure_up_to`).

### v1 versus v2 (SIMULATED, not results with children)

Version `2.0.0` also had a **floor rule** (no probing more than two bands
below the start band; prerequisites below listed as `unverified` with
`floor_reached`) and a **wrong-streak stop** (end after six wrong answers in
a row, `stopped_reason: wrong_streak`). The comparison below showed both cost
recall without real savings, so `2.1.0` switches them off. Both remain
fields of `EngineRules` for future experiments, and the API fields stay
(`floor_reached` is then always false).

Same 500 synthetic learners per row (`python -m app.sim --n 500 --seed 1
--engine v1|v2 --population default|older`; "older" = age bands 4-5,
ability U(0.3, 0.8)). Rows marked "variant" switch single v2 rules off to
show what each one does; they are measurements, not shipped settings.

| Population | Engine | Mean questions | Precision | Recall | Misdiagnosed / learner | Undecided / learner |
|---|---|---|---|---|---|---|
| default | v1 | 17.44 | 0.279 | 0.483 | 3.48 | 0.27 |
| default | v2.0 (with floor and wrong streak) | 16.76 | 0.313 | 0.394 | 2.62 | 1.40 |
| default | **v2.1 (default)** | 17.69 | 0.334 | 0.495 | 2.49 | 0.49 |
| default | variant: v2 without halving | 16.57 | 0.251 | 0.318 | 3.28 | 2.21 |
| older | v1 | 22.20 | 0.167 | 0.366 | 6.28 | 0.47 |
| older | v2.0 (with floor and wrong streak) | 17.43 | 0.182 | 0.231 | 4.28 | 3.22 |
| older | **v2.1 (default)** | 19.29 | 0.260 | 0.440 | 3.83 | 0.52 |
| older | variant: v2 without halving | 18.33 | 0.094 | 0.131 | 5.93 | 5.21 |

Reading:

- Two items per skill plus halving is what improves accuracy: fewer
  misdiagnosed skills and better precision in both groups, and about 3 fewer
  questions for older learners. Without halving, v2 is worse than v1.
- The wrong-streak stop and the floor rule save questions and spare weak
  learners, but they cost recall: they often stop just above the root cause.
  With no guessing and no slips, v2 with the streak stop finds 53% of root
  causes; without it (floor kept) 63%; the remaining misses are below the
  floor by design and are reported as `unverified`.
- Recall counts root causes below the floor as misses, although the result
  says honestly that the foundations were not checked.

Decision (2026-11-28): keep two items per skill, inference and halving;
switch the floor and wrong-streak rules off (`2.1.0`). The 24-question
budget remains the only stop besides "nothing left to test". The v2.1 rows
reproduce with `python -m app.sim --n 500 --seed 1 --engine v2 --population
default|older`.

## Known limitations

- Confidence values (0.5/0.6/0.7/0.9) are fixed heuristics, not calibrated
  probabilities.
- A non-keystone is decided by one item, so a lucky guess passes it and a
  single slip blocks all of its dependents (see the simulation above).
- The learner model in the simulation is a simple statistical assumption, not
  data about real children.
- The graph, items and thresholds need review by a maths teacher before real
  use.
