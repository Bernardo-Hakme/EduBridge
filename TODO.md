# EduBridge TODO

Derived from the `NotImplementedError` stubs, project structure, and `docs/*.md`.
Suggested order: Section 1 → 2 → 3 → 4 (each unblocks the next). Owner A = backend, Owner B = frontend.

## 1. Engine stubs (`NotImplementedError`) — Owner A

- [ ] `backend/app/engine/graph.py` · `topological_order(skills)`
  - [ ] Deterministic order, ties broken by skill-file order
  - [ ] Raise `ValueError` on cycles, missing prerequisites, duplicate IDs
  - [ ] Add a graph validation step that runs before a session starts (`docs/ADAPTIVE_ENGINE.md`)
- [ ] `backend/app/engine/adaptive.py` · `infer_mastery(skill_id, correct, skills, graph_state)`
  - [ ] Correct → mark skill + all transitive prerequisites `mastered`; never infer dependents
  - [ ] Incorrect → mark skill `gap`; leave prerequisites unproven
  - [ ] Probe success → mark prerequisite + its prerequisites `mastered`; probe failure → `gap`, continue downward
  - [ ] `ValueError` for unknown skills / inconsistent state maps
- [ ] `backend/app/engine/adaptive.py` · `choose_next_skill(skills, graph_state)`
  - [ ] Configurable mid-level starting skill (not tied to age)
  - [ ] After wrong answer: probe closest `unknown` prerequisite and mark it `probing`
  - [ ] After correct answer: next unresolved skill on the path
  - [ ] Return `None` when done; deterministic tie-breaks
  - [ ] Stop conditions: target + prerequisite chain resolved, or ~10–15 question / ~5 min budget; budget exhaustion keeps `unknown` (never mark as `gap`)
- [ ] `backend/app/engine/adaptive.py` · `build_question(skill_id, question_id)`
  - [ ] Look up generator via `content/registry.get_generator`, return a client-safe `Question`
  - [ ] Store the answer key server-side (never in `Question`)
  - [ ] `KeyError` when a skill has no generator
- [ ] `backend/app/engine/planner.py` · `build_recovery_plan(target_skill_id, skills, mastery_pct)`
  - [ ] Prerequisite closure incl. target → drop mastered → topological order
  - [ ] Practice items on the first step only
  - [ ] `ValueError` for invalid target / mastery values / graph
- [ ] Root-cause computation: `gap` skill whose direct prerequisites are all `mastered` (no-prereq skill qualifies); multiple allowed
- [ ] `backend/app/llm.py` · `teacher_explanation(profile_summary)` provider path when `llm_enabled`
  - [ ] Short, evidence-based text; fixed fallback must keep working; never generate or compute answers
- [ ] `backend/app/seed.py` · `seed_demo_data()` — insert fictional students and mastery rows; make `main()` call it

## 2. Replace the mock routes — Owner A

- [ ] `backend/app/routers/sessions.py` · `POST /sessions`: create `Student` + `TestSession` in DB, init graph state, first question from the engine
- [ ] `POST /sessions/{id}/answers`: load session (404 if missing), score server-side, save `AnswerRecord`, run `infer_mastery` / `choose_next_skill`, return real `graph_state`, set `finished`
- [ ] `GET /sessions/{id}/result`: compute profile, root causes, plan and explanation; persist/update `SkillMastery`
- [ ] `backend/app/routers/teacher.py` · `GET /teacher/class`: read real students and mastery from DB, compute `top_gap`
- [ ] Inject DB with `Depends(get_session)` (`backend/app/db.py`) — no router uses it yet
- [ ] Persist the server-side answer key per question (the DB has no column for it; add to `models.py` or a session-state store)
- [ ] Remove `MOCK:` strings and update `backend/tests/test_api_contract.py`, which asserts the mocks (`mock-q2`, `MOCK:` prefix)
- [ ] Any contract change: update `backend/app/schemas.py`, `frontend/src/api/types.ts` and `docs/API.md` together

## 3. Content — Owner A (`docs/CONTENT_GUIDE.md`)

- [ ] Expand `backend/data/skills.json` from 4 placeholders to ~20–25 skills: whole-number arithmetic, division, fractions, equivalent fractions, fraction operations, ratios, proportions, percentages
  - [ ] Unique lowercase IDs, existing prerequisites, valid DAG, plausible progression
- [ ] Question generators in `backend/app/content/generators/` for every skill
  - [ ] Bounded parameters, answer computed in Python, unique question ID, optional `options` for multiple choice
  - [ ] Avoid division by zero and ambiguous wording
  - [ ] Replace the EXAMPLE ONLY `example_addition.py`
- [ ] Import the generator modules somewhere (e.g. `content/generators/__init__.py` or app startup); they only register on import and nothing imports them now
- [ ] Generator validation for min/max params, zero, negatives, rounding, malformed choices

## 4. Tests — Owner A

- [ ] Unit tests for `graph.py`, `adaptive.py`, `planner.py` (include the worked division → multiplication example from `docs/ADAPTIVE_ENGINE.md`)
- [ ] Tests that no endpoint response ever contains an answer key
- [ ] Tests for DB-backed session flow, 404s and the invalid-graph case
- [ ] Generator tests; run `pytest`, `ruff check`, `ruff format --check .` from `backend/`

## 5. Frontend — Owner B (`frontend/src/`)

- [x] Confirm pages/components handle real (non-mock) responses: `TestPage`, `ResultPage`, `TeacherPage`, `QuestionCard`, `SkillGraph`, `ClassHeatmap`, `PlanList`, `ProfileBars`
- [x] Support `multiple_choice` questions and loading / error / finished states
- [x] Handle a larger graph (~20–25 nodes) in the dagre / React Flow layout (arrowheads, MiniMap > 12 nodes, no drag)
- [x] Keep `api/types.ts` in sync with `schemas.py` (checked; checklist added to `docs/API.md`)
- [x] Run `npm run lint` and `npm run build`; verify the SPA served by FastAPI from `frontend/dist`
- [ ] Click-through in a real browser (`/test` flow, radio-button multiple choice, 25-node graph readability) — not yet done
- [ ] Flip `SHOW_MOCK_BADGE` in `src/lib/flags.ts` to `false` once §2 replaces the mock routes
- [ ] Agree with Owner A: neutral "Answer recorded" feedback (no correct/incorrect shown to learner), 404 for unknown sessions, numeric answers arrive as strings

## 6. Demo & docs (`docs/DEMO_SCRIPT.md`)

- [ ] Replace the `TODO: Presenter A` intro with a verified fictional learner story
- [ ] Insert a verified reach/depth impact hypothesis and partner/user feedback
- [ ] Replace the mock demo steps with the real ~5-minute diagnostic flow
- [ ] Closing slide: measured results, impact metric, limitations, next step for the charity partner
- [ ] Demo checklist: `/api/health`, `/api/skills`, `/docs` work; graph states change on real answers; runs with no LLM key and offline; fictional learners only; backup recording + screenshots
- [ ] Update `docs/API.md`, `ARCHITECTURE.md` and `README.md` to drop "mock/stub" wording once implemented

## 7. Housekeeping

- [ ] Decide how to handle model changes (SQLite `create_all` doesn't migrate): delete `backend/data/edubridge.db` or add a reset command
- [ ] Verify `.env` setup (`.env.example` at repo root); never commit the DB file
- [ ] Untracked `.idea/dataSources.xml` — add to `.gitignore` or commit deliberately
