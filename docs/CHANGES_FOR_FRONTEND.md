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
