# Changes for the frontend (Person B)

Every frontend-visible change from the `feature/backend-content-db` branch,
newest phase last. `frontend/src/api/types.ts` mirrors `backend/app/schemas.py`;
`docs/API.md` has full examples.

## Phase 1: content files

- `GET /api/skills` now returns the 23 active MVP skills (`N01` ... `P01`)
  instead of the four placeholders, plus a top-level `content_version`.
- `Skill` lost `description` and `domain` (the seed has neither). New fields:
  `strand`, `nl_domain`, `year_intro`, `band`, `keystone`, `active`.
  `id`, `name` and `prerequisites` are unchanged, so `SkillGraph` keeps working.
- The graph is larger (23 nodes); the dagre layout may need more height.

## Phase 2: database

- New `DELETE /api/students/{id}` (204, cascades to sessions, answers and
  states). Not used by the current UI.
- `python -m app.seed` now creates the fictional `DEMO` cohort with students
  `Demo-01` ... `Demo-12`. Sessions for them arrive with the simulator (Phase 5).

## Phase 3: generators

- No contract change yet. Generated questions have item IDs like `G-F04-123`
  and option IDs like `G-F04-123-o2`; treat both as opaque strings.
- The `EXAMPLE ONLY` addition generator is gone.

## Phase 5: simulation

- After `python -m app.seed`, each `Demo-xx` student has one finished session
  produced by a synthetic learner through the real engine. Their results carry
  `is_simulated: true`; the UI must label them as simulated, not as real
  learner outcomes.

## Phase 6: API (breaking; types.ts and the pages were updated to compile)

What changed in the contract (details in `docs/API.md`):

- **Errors** are always `{error: {code, message}}`. `client.ts` now puts
  `code: message` into the thrown `Error`.
- **Starting a session** needs a student: `POST /api/cohorts/{code}/students`
  (`alias`, `age_band`, `ui_lang`), then `POST /api/sessions` with
  `{student_id}`. `student_name` is gone. `api.startDemoSession(alias)` enrols
  the alias in the seeded `DEMO` cohort with `DEFAULT_AGE_BAND = 3` (ages
  10-12) because the test page has no age input. **Run `python -m app.seed`
  first**, otherwise starting fails with `cohort_not_found`. An age-band picker
  (and a language picker) on the test page is the obvious next UI step.
- **Question**: `id` -> `item_id`, `prompt` -> `stem`; `options` are now
  `{id, text}` objects and the client submits the option **ID**. New fields:
  `seq`, `lang`, `translation`, `language_load`, `fluency`, `visual`.
- **Answer request**: `{item_id, chosen_option_id}` or
  `{item_id, numeric_answer}`, optional `response_ms`.
- **Answer response**: `correct` and `finished` are gone (no correctness to
  students). Use `status: "next" | "done"`; also `questions_asked`.
- **Graph states**: new type `GraphNodeState`. The default student view only
  sends `unknown`, `probing`, `assessed`; `?view=tutor` sends
  `mastered`, `inferred_mastered`, `gap`, `blocked` too. `skillStateColors`
  covers all seven.
- **Result**: `GET /api/sessions/{id}/result` is the tutor view
  (`TutorResultResponse`): `profile`/`mastery_pct` were replaced by
  `skill_states` (status, confidence, source, counts); `root_causes` are
  `{skill_id, name}`; `explanation` is `{text, source}`; plan steps have
  `name`, `reason`, `reason_text`, `observed_misconceptions`, `resources`,
  `suggested_practice` (no `practice_items`). New: `blocked`, `unverified`,
  `misconceptions`, `language_flags`, `is_simulated`, versions.
- **Student result**: new `GET /api/sessions/{id}/next-steps`
  (`message`, `next_steps`), no scores. Not wired into a page yet.
- **Teacher view**: `GET /api/teacher/class` now 307-redirects to
  `GET /api/cohorts/DEMO/heatmap` (`HeatmapResponse`): per student `states`
  (skill -> status), `root_causes`, `is_simulated`. Percentages are gone.
- **Skills**: `?lang=`, `?band=`, `?active=false`; `Skill` gained `name_lang`
  and `translation`.

Minimal UI edits made so the build passes (no redesign):

- `TestPage`: name field became "Alias" (no real names), submits option IDs,
  no correct/incorrect message, shows "Answer saved".
- `QuestionCard`: renders `stem` and option texts, button says "Next", and
  shows a small "Machine translation, not yet reviewed" note when
  `translation === "machine"`.
- `ResultPage`, `ProfileBars`, `PlanList`: show tutor result fields; the
  explanation header shows its source and "SIMULATED learner" when relevant.
- `TeacherPage`, `ClassHeatmap`: status cells instead of percentages, column
  headers are skill IDs (name in the tooltip), simulated rows are labelled.
- `App` footer and `HomePage` copy no longer say "mock"; they say demo data is
  fictional and simulated, and content is machine-translated.

## Frontend follow-up (done)

- **Visuals:** `QuestionVisual` draws every `question.visual` type in
  `items.json` (`dots`, `parts`, `grid`, `bar_chart`, `shapes`) as inline SVG,
  after the runtime guard `lib/visual.ts`; unknown payloads show a notice.
- **Test page:** alias, age-band picker (1-5, default 3) and language picker
  (`en`/`de`/`uk`; Arabic is not offered until RTL exists). Options are large
  radio cards. `response_ms` is measured silently and sent for every answer;
  there is no visible timer anywhere, and fluency items say "no time limit".
- **Machine translation:** one `MachineTranslationBadge` on questions, the
  skill graph (plus a ⚠ per node), next steps, tutor result and teacher view.
- **Next steps:** `/next-steps/:sessionId?lang=` (learner view, no scores);
  the test page navigates there when `status === "done"`. Tutor result stays at
  `/result/:sessionId?lang=`.
- **Resources:** `ResourceLinks` in `PlanList` renders verified resources as
  new-tab links (`rel="noopener noreferrer"`, http(s) only) and a placeholder
  slot while none are verified.
- **Graph / simulated:** top-to-bottom dagre layout sized for 23 skills,
  `StateLegend` for all seven states, tutor states on the result page;
  simulated sessions get a banner (result, teacher) and a chip per heatmap row.
- The client always sends `?lang=`: without it the browser's
  `Accept-Language` overrides the session language on result and next steps.

## Frontend polish (done)

- **State colours:** `lib/skillStateColors.ts` holds one theme per state
  (`solid`, `tint`, `ink`, `glyph`, `dashed`), checked for WCAG contrast
  (solid ≥4.5:1 on white, ink ≥4.5:1 on tint). Glyphs (✓ ≈ ✗ ⊘ ▶ •) and dashed
  outlines for untested states mean colour is never the only cue.
- **Site language:** the translate button at the top right of the header
  switches all UI text between en/de/uk (`src/i18n/`, persisted in
  `localStorage["edubridge.uiLang"]`, sets `<html lang>`). It also sets the
  content `?lang=` for Home, Teacher and a Result URL without `?lang=`. The
  diagnosis-language picker on the test page is separate and unchanged. The de/uk
  UI strings are machine-written, so a compact badge sits next to the switcher;
  content machine-translation badges are unchanged.
- **Skill graph:** top-to-bottom dagre tree (`lib/skillLayout.ts`,
  `longest-path` ranker, generous spacing). Edges follow dagre's routed points
  (`DagreEdge`), so none passes through a node. Arrows point prerequisite →
  skill, and hovering a node highlights its edges. All 23 nodes and 36
  prerequisite edges are kept exactly.
- **Home legend:** tutor states only (no `probing`/`assessed`).
- **Result bars:** one bar per strand (Number, Fractions, Ratio, Algebra,
  Geometry, Data, Text Problems, by skill-ID prefix; `lib/strands.ts`) with the
  summed "right / total" from `n_correct`/`n_items`. The fill width equals the
  ratio, and its colour runs over five stops: red 0 %, orange 25 %, yellow 50 %,
  light green 75 %, green 100 %. Strands without answers (Geometry and Data
  have no active skills yet) show "Not asked". Confidence is not shown.
- **Graph interaction:** hover highlighting no longer re-renders the graph:
  per-skill CSS rules are generated once and hovering only sets `data-focus` on
  the graph box. The mouse wheel / trackpad zooms (0.2×–2×), and panning is
  bounded to the tree.

Open questions for the backend:

- `visual` is untyped and has no alt text; the `shapes` visual cannot be
  matched to the shuffled option IDs and its option texts name the answer;
  `bar_chart` labels are English only.
- `SkillRef`, plan step names, `NextStepsResponse.message` and
  `explanation.text` carry no `translation`; the UI infers "machine" from
  `lang != "en"`. `NextStepsResponse` has no `is_simulated`.
- `Q-F01`: option `3/4` (the unshaded part) has no misconception tag.

## Resources

- `Resource` gained `provider` and `audience` (`learner` | `tutor`). Show
  learner resources on the next-steps view and tutor resources in the plan.
- Lists stay empty until a person marks candidates `verified` in
  `backend/data/resources.json`; handle the empty state.

## Region (country) for resources

- `POST /api/cohorts` accepts optional `region` (two-letter country code where
  the group is taught, e.g. `DE`); `Cohort` returns it. The seeded `DEMO`
  cohort is `DE`. Never ask for or store a learner's origin.
- `Resource` gained `regions` and `curriculum`.
- Tutor result and next steps gained `region` (cohort default, `?region=`
  overrides). Plan resources: tutor resources in the tutor's `lang`, learner
  resources in the session language.
- **Breaking:** `NextStepsResponse.next_steps` items are now
  `{skill_id, name, resources}` (`NextStep`).
- `/api/skills/{id}/resources` accepts `?region=` and `?audience=`.
- Database schema is now version 3: run `python -m app.seed --reset` once.

## Remembering the session in the browser

- `POST /api/sessions` sets an `HttpOnly` cookie; the frontend never handles
  the ID. On app load (or the result page), call `api.getCurrentSession()`:
  - `in_progress`: show `question` and continue answering (resume);
  - `finished`: link to `/result/<session_id>` or the next-steps view;
  - `404 no_current_session`: show the start form.
- Add a "Next learner" / "Not me" button calling
  `api.forgetCurrentSession()`, and show `student_alias` so a child on a
  shared tablet notices a session that is not theirs.
- `api.getSession(id)` returns the same view by ID.
- Uses the Vite proxy (same origin), so cookies work without CORS settings.

## Feedback after the diagnostic

- **Learner** (`/next-steps`, finished sessions only): each `NextStep` has
  `tips: {text, lang, translation}[]`, friendly explanations of the traps the
  learner fell into. No codes or counts. Show them under each skill.
- **Tutor** (`/result`): `observed_misconceptions[]` gained
  `tutor_explanation`, `explanation_lang`, `translation`; new `answers[]`
  (`AnswerReview`) lists each question, the learner's answer, the correct
  answer and the misconception. Good for an "answer review" table.
- All explanation texts are AI-drafted (`translation: "machine"`, also in
  English): label them, for example "AI-drafted, not yet reviewed by a
  teacher".
- Nothing new appears during the test; the endpoints return 409 until the
  session is finished.

## Tutor session brief

- New `GET /api/sessions/{id}/brief?minutes=30` (`api.getSessionBrief(id,
  minutes)`, type `SessionBriefResponse`), finished sessions only.
- Suggested UI: a "Plan next session" button on the result page with a
  15/30/45/60-minute choice; render `blocks` as a timeline (title, minutes,
  instructions, resources), then `check_questions` with answers (tutor only),
  `notes`, and `coach_note`.
- Label blocks with `ai_drafted: true` and de/uk briefs (`translation:
  "machine"`) as not yet reviewed; show "simulated" when `is_simulated`.

## Engine v2

- New sessions use engine `2.0.0` (more questions per skill; the question
  flow itself is unchanged for the UI). Old sessions keep `1.0.0`.
- Tutor result: `stopped_reason` can be `wrong_streak`; new `floor_reached`,
  `floor_band` and `secure_up_to` (`StrandProgress[]`). Show "secure up to
  X, gap from Y" per strand, and a hint when `floor_reached` is true.
- The brief adds notes for `floor_reached` and `wrong_streak`.
- Generated items for `N01` and `F01` carry `visual` (`dots`, `parts`), so
  drawing visuals matters more now.

- Update: the default engine is now `2.1.0`, which has no floor and no
  wrong-streak stop. `floor_reached` stays in the API but is false for new
  sessions; `wrong_streak` only appears for old `2.0.0` sessions.
