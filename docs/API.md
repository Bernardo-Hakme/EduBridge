# API contract

Base prefix: `/api`. During development, Vite forwards these paths to the
Django backend. Swagger/OpenAPI is available at `/docs` (ReDoc at `/redoc`,
the document at `/openapi.json`; it is kept in
`backend/app/api/static_docs/openapi.json`).

All shapes are declared in `backend/app/schemas.py` and mirrored in
`frontend/src/api/types.ts`. Examples below are real responses from the
backend (shortened where marked `...`).

## Rules that hold for every endpoint

- **No answer keys to students.** Questions, answer responses and next steps
  never contain `correct_option_id`, correctness, or misconception IDs.
  Misconceptions appear only in the tutor result, after the session finished.
- **Options are IDs.** The server shuffles options with a seed derived from the
  session and item and sends option IDs; clients submit the ID, never a
  position.
- **Language.** `?lang=en|de|uk` wins; an unsupported value returns `400
  unsupported_language`. Otherwise the first supported language in
  `Accept-Language` is used (unsupported ones there are skipped), then the
  session's or student's language, then `DEFAULT_LANG` (`en`). Texts missing in
  a language fall back to English. Every translated text carries
  `translation: "source" | "machine" | "reviewed"`; all `de` and `uk` content is
  currently `machine`. The frontend does not show a badge for it (removed on
  2026-11-28); the label stays in the API for when translations are reviewed.
- **One error shape:** `{"error": {"code": "...", "message": "..."}}` for every
  4xx/5xx, including validation errors (`validation_error`) and unknown routes
  (`not_found`).
- **No authentication** (out of scope for the hackathon). Anyone who can reach
  the API can read tutor results; do not deploy with real learners.

## Health

`GET /api/health`

```json
{
  "status": "ok",
  "content_version": "0.2.0+5c94cc3a18e8",
  "engine_version": "2.1.0",
  "active_skills": 23,
  "active_items": 25,
  "generators": 13,
  "languages": ["en", "de", "uk"]
}
```

`active_items` counts static items of active skills; `generators` counts skills
with a question generator.

## Skills

`GET /api/skills?band=&active=true&lang=`

- `band` (1-5): only skills of that band.
- `active` (default `true`): `false` also returns inactive skills.

```json
{
  "content_version": "0.2.0+5c94cc3a18e8",
  "lang": "de",
  "skills": [
    {
      "id": "N01",
      "name": "Zählen und Anzahl bis 20",
      "name_lang": "de",
      "translation": "machine",
      "strand": "number",
      "nl_domain": "Getallen",
      "year_intro": 1,
      "band": 1,
      "keystone": false,
      "active": true,
      "prerequisites": []
    }
  ]
}
```

`GET /api/skills/{id}/resources?lang=&region=&audience=` returns verified
resources only, best match first: in `lang` (English only if none), resources
for `region` (two-letter country code, case-insensitive) before universal ones,
other countries' resources dropped. Each has `skill_id`, `title`, `url`,
`provider`, `language`, `format`, `audience` (`learner`/`tutor`), `regions`,
`curriculum`, `level`, `license`. An invalid region returns `400
invalid_region`.
Only verified entries are returned (85 signed off on 2026-11-28: the first
pick per skill, audience and language). Example:

```json
{"skill_id": "N04", "lang": "de", "region": null, "resources": [
  {"skill_id": "N04", "title": "Aufgaben zur Subtraktion",
   "url": "https://de.serlo.org/mathe/25674/aufgaben-zur-subtraktion",
   "provider": "Serlo", "language": "de", "format": "exercises",
   "audience": "learner", "regions": null, "curriculum": null, "level": null,
   "license": "CC BY-SA 4.0"}]}
```

Unknown skill: `404 skill_not_found`.

## Cohorts and students

`POST /api/cohorts` with `{"name": "Tuesday group", "region": "DE"}` returns
`201`. `region` is optional: the country where the group is taught (never a
learner's origin), used to prefer local resources.

```json
{
  "id": "6ac71345-e305-4a1d-b48f-788f940aa10f",
  "name": "Tuesday group",
  "join_code": "U48CE3",
  "region": "DE",
  "created_at": "2026-11-28T14:47:01.580960Z"
}
```

`POST /api/cohorts/{code}/students` (code is case-insensitive) with
`{"alias": "Lion-7", "age_band": 3, "ui_lang": "en"}` returns `201` and the
student (`id`, `cohort_id`, `alias`, `age_band`, `ui_lang`, `created_at`). The
alias must be a pseudonym; there are no fields for names, contact details or
origin. Unknown cohort: `404 cohort_not_found`; unsupported `ui_lang`: `400`.

`DELETE /api/students/{id}` returns `204` and deletes the student with all of
their sessions, answers and skill states. Unknown ID: `404 student_not_found`.

## Start a session

`POST /api/sessions?view=student` with `{"student_id": "...", "ui_lang": "en"}`
(`ui_lang` optional; defaults as described under Language) returns `201`:

```json
{
  "session_id": "7bc4e2b3-98cb-414e-942b-6acad9ae6007",
  "student_id": "...",
  "status": "next",
  "start_band": 2,
  "max_questions": 24,
  "first_question": {
    "item_id": "Q-F02",
    "skill_id": "F02",
    "seq": 1,
    "type": "multiple_choice",
    "stem": "Which is larger: 1/3 or 1/5?",
    "options": [
      {"id": "Q-F02-o1", "text": "1/3"},
      {"id": "Q-F02-o0", "text": "They are equal"},
      {"id": "Q-F02-o2", "text": "1/5"}
    ],
    "lang": "en",
    "translation": "source",
    "language_load": "low",
    "fluency": false,
    "visual": null
  },
  "graph_state": {"F02": "probing", "N01": "unknown", "...": "..."}
}
```

`visual` describes a picture the item needs (for example
`{"type": "dots", "count": 7}` for `Q-N01`); the client must draw it.
`fluency: true` marks fact-recall items. They are **untimed**: never show a
countdown. `response_ms` may be sent with the answer; it is stored but never
used to score.

## Resume or reopen a session (no accounts)

`POST /api/sessions` also sets a cookie `edubridge_session` holding only the
session ID (`HttpOnly`, `SameSite=Lax`, path `/api`, lifetime
`SESSION_COOKIE_HOURS`, default 24; `Secure` when `SESSION_COOKIE_SECURE=true`).
The session and its result stay in the database; the cookie only remembers
which one belongs to this browser.

- `GET /api/sessions/current?view=student`: this browser's latest session.
  `404 no_current_session` (and the cookie is cleared) if there is none, it
  is older than the cookie lifetime, or the student was deleted.
- `DELETE /api/sessions/current`: `204`, forgets the session on this device
  ("next learner"). Nothing is deleted from the database.
- `GET /api/sessions/{id}?view=student`: the same view by ID.

```json
{
  "session_id": "7bc4e2b3-98cb-414e-942b-6acad9ae6007",
  "student_alias": "Lion-7",
  "status": "in_progress",
  "lang": "en",
  "questions_asked": 3,
  "max_questions": 24,
  "started_at": "2026-11-28T14:47:01Z",
  "finished_at": null,
  "question": {"item_id": "Q-F01", "...": "..."},
  "graph_state": {"F01": "probing", "...": "..."}
}
```

While `in_progress`, `question` is the question on screen; answer it with
`POST /api/sessions/{id}/answers` to continue. When `finished`, `question` is
`null`; open `/next-steps` (learner) or `/result` (tutor). Student-safe: no
correctness and no misconceptions.

Shared devices: show the alias and offer a "next learner" button that calls
`DELETE /api/sessions/current`, so the next child does not see the previous
child's session.

## Submit an answer

`POST /api/sessions/{id}/answers?view=student`

```json
{"item_id": "Q-F02", "chosen_option_id": "Q-F02-o1", "response_ms": 4200}
```

Numeric items take `{"item_id": "...", "numeric_answer": "0,5"}` instead.
Exactly one of `chosen_option_id` and `numeric_answer` must be sent. Numeric
input accepts `,` or `.` as decimal separator and spaces (including thin and
no-break spaces) as thousands separators. A single `.` or `,` is always read as
a decimal separator (`"1.250"` = 1.25); with both, the last one is the decimal
separator (`"1.250,5"` = 1250.5); one separator repeated is a thousands
separator (`"1.250.000"`). No current item is numeric; the path exists for
future items.

```json
{
  "status": "next",
  "next_question": {
    "item_id": "G-F02-1026475116",
    "skill_id": "F02",
    "seq": 2,
    "type": "multiple_choice",
    "stem": "Which fraction is the largest?",
    "options": [
      {"id": "G-F02-1026475116-o0", "text": "1/3"},
      {"id": "G-F02-1026475116-o1", "text": "1/11"},
      {"id": "G-F02-1026475116-o2", "text": "2/7"}
    ],
    "lang": "en",
    "translation": "source",
    "language_load": "low",
    "fluency": false,
    "visual": null
  },
  "questions_asked": 1,
  "graph_state": {"F02": "probing", "N01": "unknown", "...": "..."}
}
```

When the run ends, `status` is `"done"` and `next_question` is `null`.

- `graph_state` with `view=student` (default) uses only `unknown`, `probing`
  (current skill) and `assessed` (tested at least once), so it never reveals
  whether an answer was right. `view=tutor` returns the engine states
  `unknown | mastered | gap | inferred_mastered | blocked` plus `probing`.
- `item_id` must be the question the session is showing, otherwise `409
  item_mismatch`.
- Re-sending an item that was already answered is idempotent: nothing is
  stored (the first answer wins) and the current state is returned.
- Errors: `422 invalid_answer` (missing or both fields, wrong field for the
  item type), `422 unknown_option`, `422 unparseable_number`, `409
  session_not_active`, `404 session_not_found`.

## Tutor result

`GET /api/sessions/{id}/result?lang=&region=` (`409 session_not_finished`
before the end). `region` defaults to the student's cohort region. Plan steps
list tutor resources in the requested language and learner resources in the
session language:

```json
{
  "session_id": "7bc4e2b3-98cb-414e-942b-6acad9ae6007",
  "student_alias": "Lion-7",
  "is_simulated": false,
  "content_version": "0.2.0+5c94cc3a18e8",
  "engine_version": "2.1.0",
  "lang": "en",
  "region": "DE",
  "questions_asked": 16,
  "stopped_reason": "complete",
  "root_causes": [
    {"skill_id": "N06", "name": "Division as sharing/grouping, fact families"}
  ],
  "plan": [
    {
      "step": 1,
      "skill_id": "N06",
      "name": "Division as sharing/grouping, fact families",
      "reason": {"code": "root_cause", "skill_ids": []},
      "reason_text": "Root cause: all prerequisites are mastered.",
      "observed_misconceptions": [
        {
          "id": "OPERATION_CONFUSION",
          "description": "Picks the wrong operation (adds instead of divides/multiplies, etc.).",
          "count": 2,
          "tutor_explanation": "The learner applies a different operation than the one shown. Ask them to say the operation aloud and estimate first; check whether the answer should be bigger or smaller.",
          "explanation_lang": "en",
          "translation": "machine"
        }
      ],
      "resources": [],
      "suggested_practice": 6
    }
  ],
  "blocked": [{"skill_id": "N10", "name": "Long division, remainders"}],
  "unverified": [],
  "misconceptions": [
    {
      "id": "BIGGER_DENOM_BIGGER_FRAC",
      "description": "Thinks a larger denominator means a larger fraction.",
      "count": 2
    }
  ],
  "skill_states": [
    {
      "skill_id": "N01",
      "name": "Counting and cardinality to 20",
      "status": "inferred_mastered",
      "confidence": 0.9,
      "source": "inferred",
      "n_items": 0,
      "n_correct": 0
    }
  ],
  "answers": [
    {
      "seq": 1,
      "item_id": "Q-F02",
      "skill_id": "F02",
      "skill_name": "Fractions on the number line, equivalence",
      "stem": "Which is larger: 1/3 or 1/5?",
      "chosen_option_id": "Q-F02-o2",
      "chosen_text": "1/5",
      "correct_text": "1/3",
      "is_correct": false,
      "misconception_id": "BIGGER_DENOM_BIGGER_FRAC",
      "misconception_description": "Thinks a larger denominator means a larger fraction."
    }
  ],
  "language_flags": [],
  "explanation": {
    "text": "Start with Division as sharing/grouping, fact families: the check found a gap there, while the skills it builds on look secure. ...",
    "source": "template"
  }
}
```

- `stopped_reason`: `complete` or `max_questions` (`wrong_streak` only for
  sessions run with engine `2.0.0`).
- `floor_reached` / `floor_band`: only engine `2.0.0` had a floor; with the
  default `2.1.0`, `floor_reached` is always false and `floor_band` is 1.
- `secure_up_to`: per strand, `{strand, secure, first_gap}`, the highest
  skill the learner is secure in and the first gap ("fractions: secure up to
  unit fractions, gap from equivalence").
- `reason.code` is `root_cause`, `blocked_by` (with the gap skills below) or
  `unverified_prerequisites` (the run stopped before checking them).
- `suggested_practice` is a placeholder heuristic, not an evidence-based dose.
- `confidence` values are fixed heuristics (0.5-0.9), not probabilities.
- `is_simulated: true` marks sessions answered by a synthetic learner (the
  `DEMO` cohort). Show that label; never present them as real outcomes.
- `explanation.source` is `template` (offline, default) or `llm` (optional
  Claude rephrasing, see `LLM_ENABLED`). Misconception `description` and
  `misconception_description` are a one-sentence summary in `lang` (taken from
  the AI-drafted tutor text, so `machine` in de/uk), with no trailing full
  stop; English if no translation exists.
- `language_flags` lists skills where the number version of a verbal/non-verbal
  item pair was right and the word version wrong.
- `answers` reviews every question in order: the learner's choice, the correct
  answer and the misconception the choice revealed (`null` for wrong options
  without a known cause). Tutor view only, and only after the session is
  finished.
- `observed_misconceptions[].tutor_explanation` says why learners make the
  error and what to try. All explanation texts are AI drafts
  (`translation: "machine"`, English included) until a teacher reviews them;
  label them in the UI.

## Tutor session brief

`GET /api/sessions/{id}/brief?minutes=30&lang=&region=`: a ready-to-use plan
for the next tutoring session (`409 session_not_finished` before the end;
`minutes` 15-90, otherwise `422`). Built from the stored result, so it is
deterministic; only `coach_note` may come from the optional LLM.

- `blocks` add up to exactly `minutes`: `warm_up` (5 min, 3 under 20) on the
  closest prerequisite the learner masters, then per focus skill (root causes
  first; 1 skill under 20 free minutes, 2 under 40, else 3) an `explain` block
  (the tutor explanation of the most frequent misconception, `ai_drafted:
  true`) and a `practice` block (resources, suggested number of tasks), then a
  `check` block (5 min). Without gaps: `warm_up` and `extend`.
- `check_questions`: freshly generated questions for focus skills that have a
  generator, never ones from the diagnostic, with options and `answer` (tutor
  view only).
- `focus` and `later` split the plan into this session and later ones.
- `notes`: simulated learner, language barrier, unverified prerequisites.
- `translation`: `machine` for the de/uk wording of the brief.

```json
{
  "session_id": "a69d92a4-...",
  "student_alias": "Lion-7",
  "is_simulated": false,
  "lang": "en",
  "translation": "source",
  "region": "DE",
  "minutes": 30,
  "focus": [
    {"skill_id": "N06", "name": "Division as sharing/grouping, fact families"},
    {"skill_id": "F01", "name": "Unit fractions and equal partitioning"}
  ],
  "later": [{"skill_id": "F02", "name": "Fractions on the number line, equivalence"}],
  "blocks": [
    {"kind": "warm_up", "minutes": 5, "title": "Warm-up: Multiplication concept and tables to 10x10", "instructions": "A few quick tasks on ...", "skill_id": "N05", "skill_name": "...", "misconceptions": [], "resources": [], "ai_drafted": false},
    {"kind": "explain", "minutes": 4, "title": "Explain: Division as sharing/grouping, fact families", "instructions": "The learner applies a different operation than the one shown. ...", "skill_id": "N06", "skill_name": "...", "misconceptions": ["Picks the wrong operation (adds instead of divides/multiplies, etc.)."], "resources": [], "ai_drafted": true},
    {"kind": "practice", "minutes": 6, "title": "Practice: Division as sharing/grouping, fact families", "instructions": "About 6 short tasks: ...", "skill_id": "N06", "skill_name": "...", "misconceptions": [], "resources": [], "ai_drafted": false},
    {"kind": "check", "minutes": 5, "title": "Exit check", "instructions": "A few quick questions on today's skills (answers below). ...", "skill_id": null, "skill_name": null, "misconceptions": [], "resources": [], "ai_drafted": false}
  ],
  "check_questions": [
    {"skill_id": "N06", "item_id": "G-N06-596361179", "stem": "6 ÷ 2 = ?", "options": ["8", "4", "3"], "answer": "3"}
  ],
  "notes": [],
  "coach_note": {"text": "In this 30-minute session, focus on ...", "source": "template"}
}
```

## Student next steps

`GET /api/sessions/{id}/next-steps?lang=&region=`: a short, score-free view
for the learner, available only after the session is finished (`409
session_not_finished` before). Each step carries up to two `tips` (friendly
explanations of the traps the learner fell into, with their own example,
never a test question, no codes or counts; AI-drafted, `translation:
"machine"`) and learner resources (empty until resources are verified):

```json
{
  "session_id": "7bc4e2b3-98cb-414e-942b-6acad9ae6007",
  "lang": "de",
  "region": "DE",
  "message": "Danke! Als Nächstes übst du: Division als Verteilen und Aufteilen, Umkehraufgaben, Stammbrüche und gleich große Teile.",
  "next_steps": [
    {
      "skill_id": "N06",
      "name": "Division als Verteilen und Aufteilen, Umkehraufgaben",
      "tips": [
        {
          "text": "Schau zuerst auf das Zeichen und sag, was es bedeutet: '·' heißt Gruppen von, ':' heißt gerecht verteilen. 35 : 5 fragt, wie viele in jeder von 5 Gruppen sind: 7.",
          "lang": "de",
          "translation": "machine"
        }
      ],
      "resources": []
    },
    {"skill_id": "F01", "name": "Stammbrüche und gleich große Teile", "tips": [], "resources": []}
  ]
}
```

## Cohort heatmap

`GET /api/cohorts/{code}/heatmap?lang=`: one row per student, from their
latest finished session.

```json
{
  "cohort": {"id": "...", "name": "Demo cohort (fictional learners, simulated answers)", "join_code": "DEMO", "created_at": "..."},
  "lang": "en",
  "skills": [{"id": "N01", "name": "Counting and cardinality to 20", "...": "..."}],
  "students": [
    {
      "id": "...",
      "alias": "Demo-01",
      "age_band": 1,
      "session_id": "...",
      "finished_at": "2026-11-28T14:30:00Z",
      "is_simulated": true,
      "states": {"N01": "inferred_mastered", "N04": "gap", "...": "..."},
      "root_causes": ["N04", "A01", "P01"]
    }
  ]
}
```

`states` omits skills that are still `unknown`. Students without a finished
session have `session_id: null` and empty `states`.

`GET /api/teacher/class` (deprecated) redirects with `307` to
`/api/cohorts/DEMO/heatmap`.
