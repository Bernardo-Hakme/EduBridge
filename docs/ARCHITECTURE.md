# Architecture

## Context

EduBridge (SecondChance engine) is a hackaTUM 2026 / IMC Trading Charity
Challenge project: an adaptive maths diagnostic for children whose schooling
was interrupted. It gives a tutor the root-cause gap and a recovery order, not
a score. Judging covers technical solution, impact (reach and depth), and
presentation.

Design consequences:

- Diagnose by skill, never by age: start one band below the age band, move
  down on failure.
- Language is a confound: prefer language-light items, keep verbal/non-verbal
  item pairs, store text per language, label machine translations.
- Honesty: simulated data is labelled in code, API, docs and UI.

## System diagram

```mermaid
flowchart TD
  Browser[React + TypeScript browser app]
  Vite[Vite dev server :5173]
  Django[Django + DRF :8000<br/>Gunicorn in production]
  Content[backend/data/*.json<br/>validated at startup]
  Generators[Question generators<br/>seeded, computed distractors]
  Engine[Engine: graph, adaptive rules, planner<br/>pure, replayed per request]
  Service[Session service: diagnostic.py]
  SQL[(SQLite / Django ORM<br/>FK cascade, WAL)]
  Sim[Simulator: synthetic learners]
  Seed[Seed: DEMO cohort]
  LLM[Optional Claude explanation<br/>3 s timeout, template fallback]

  Browser -->|/api requests| Vite
  Vite -->|proxy /api| Django
  Django --> Service
  Service --> Engine
  Engine --> Content
  Engine --> Generators
  Service --> SQL
  Seed --> Service
  Seed --> Sim
  Sim --> Engine
  Django -. optional .-> LLM
  Production[Built frontend/dist]
  Django -->|static files + SPA fallback| Production
  Nginx[Optional Nginx<br/>TLS, cached /assets] -->|proxy| Django
```

## Data flow of one session

1. Startup: `get_content()` loads and validates `skills.json`, `items.json`,
   `misconceptions.json` and `resources.json`, including generator output. Any
   rule violation stops the app with a list of problems. Then missing tables
   are created (`manage.py migrate`, also run when the server starts); a
   database from another schema version stops startup too.
2. `POST /api/sessions`: the engine picks the first probe (median-depth
   keystone of the start band) and its first item. The session stores
   `current_item_id`, the shuffled option order, `start_band`,
   `content_version` and `engine_version`.
3. `POST /api/sessions/{id}/answers`: the service checks the item is the
   current one, scores the option (or number) server-side, stores an `Answer`
   (with `item_seed` for generated items and `response_ms`), replays the
   engine from all answers, writes `SkillState` rows, and chooses the next item.
   When the engine stops, `result_json` is written and the session is
   `finished`.
4. Result endpoints read `result_json` and render the tutor view (plan,
   misconceptions, resources, explanation) or the student next-steps view.

## Design decisions

- **Content is version-controlled JSON, not database rows.** The database holds
  only learner-specific state. Each session records the `content_version`
  (semver + content hash) and `engine_version` it ran with.
- **Pure, replayable engine.** `DiagnosticRun` is rebuilt from stored answers
  on every request. The same answers give the same states and next item, which
  makes the engine easy to test and simulate, and makes repeated submissions
  idempotent.
- **Reproducible generated items.** Item `G-<skill>-<seed>` is rebuilt from
  its seed; the seed comes from the session ID and position.
- **No answer keys to the client.** Answer keys and misconception tags stay on
  the server; options are sent as IDs in a per-session order; the student
  graph view hides outcomes.
- **Parallel ownership.** Person A owns backend, engine and content; Person B
  owns frontend. Contract changes update `schemas.py`, `types.ts` and
  `API.md` together and are listed in `docs/CHANGES_FOR_FRONTEND.md`.
- **One local deployment.** Vite proxies `/api` in development. In production,
  Django (under Gunicorn, managed by systemd) serves the built SPA as well,
  avoiding CORS setup; Nginx in front is optional (`deploy/`).
- **Django with the original contracts.** The backend moved from FastAPI to
  Django + DRF without any visible change: the Pydantic models in
  `schemas.py` still define requests and responses, and a recorded corpus of
  the FastAPI backend's responses is replayed in the tests
  (see `docs/DJANGO_MIGRATION.md`).
- **Offline-first.** The LLM is off by default; the template explanation, all
  content and the engine work without network access or an API key.
- **Privacy by design.** Students are aliases with an age band and UI
  language; deleting a student cascades. See the privacy note in the README.
