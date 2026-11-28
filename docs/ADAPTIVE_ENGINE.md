# SecondChance adaptive engine

Implementation: `backend/app/engine/graph.py`, `adaptive.py`, `planner.py`
(engine version `1.0.0`, see `app/engine/__init__.py`). Tests:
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
   fallback (none are verified yet, so the list is empty), and a suggested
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

## Known limitations

- Confidence values (0.5/0.6/0.7/0.9) are fixed heuristics, not calibrated
  probabilities.
- A non-keystone is decided by one item, so a single slip on it blocks all of
  its dependents. The simulation (`python -m app.sim`) measures how often the
  rules misdiagnose synthetic learners; those numbers are simulated, not
  results with children.
- The graph, items and thresholds need review by a maths teacher before real
  use.
