# EduBridge

## 1. Project pitch

Children whose education was interrupted by conflict, poverty, displacement, or
migration can have foundational knowledge gaps that do not match their age or
grade. A tutor may know that a learner is struggling with math without having
time to determine which earlier skill is causing the difficulty.

**EduBridge**, powered by the proposed **SecondChance** diagnostic engine, is a
starter for an adaptive math diagnostic and recovery-planning app. It is designed
to help tutors identify likely root-cause gaps, plan the next practice step, and
spend less time on operational diagnosis and more time supporting learners. This
fits the Charity Challenge pattern of building tools that save work for people
already doing social good.

The project is scoped for the 24-hour, two-person **hackaTUM 2026 / IMC Trading
Charity Challenge**. The brief mentions The Bridge Learning Interventions,
IMC Weekendschool, Codam, Stichting Prisma, Bon Timoun, and Room to Read. The
judging criteria are technical solution, impact (reach and depth), and
presentation. A clear, reliable live demo matters.

```mermaid
flowchart LR
  Learner[Learner / tutor] --> UI[React + TypeScript UI]
  UI -->|fetch /api| API[Django + DRF]
  API --> Content[Content JSON: skills, items, misconceptions, resources]
  API --> Engine[SecondChance engine: adaptive rules + planner]
  Engine --> Generators[Question generators with computed distractors]
  API --> DB[(SQLite via Django ORM)]
  Sim[Simulator: synthetic learners] --> Engine
  UI -->|React Flow + dagre| GraphView[Skill DAG visualization]
  OptionalLLM[Optional Claude explanation] -. template fallback works offline .-> API
```

**Status:** the diagnostic engine, content (23 active skills), question
generators, database and API are implemented. Content translations (German,
Ukrainian) are machine translations awaiting native review. The demo cohort is
fictional and its answers are **simulated**; there are no results with real
children.

### Screenshots

![Home page with the 23-skill math graph](docs/screenshots/01-home-skill-graph.webp)

| Start a diagnostic | Adaptive question, probed skill highlighted |
|---|---|
| ![Diagnostic setup with alias, age group and language](docs/screenshots/02-diagnostic-start.webp) | ![Diagnostic question with the probed skill highlighted in the graph](docs/screenshots/03-diagnostic-question.webp) |

| Learner profile and recommended learning path | Skill graph after the diagnostic |
|---|---|
| ![Learning profile with root causes and linked free resources](docs/screenshots/05-learner-profile-plan.webp) | ![Skill graph showing mastered, inferred-mastered and gap skills](docs/screenshots/06-learner-skill-graph.webp) |

| Answers per strand | Teacher view: class skill snapshot |
|---|---|
| ![Correct answers per math strand](docs/screenshots/07-answers-per-strand.webp) | ![Teacher heatmap of learners by skill with root causes](docs/screenshots/04-teacher-class-snapshot.webp) |

## 2. Prerequisites and installation

Assume Git, VS Code, Python, Node.js, and (if desired) a SQLite CLI are not
installed. Use an account with permission to install software. Restart the
terminal after installing tools if a command is not found.

### Git

- **Windows (PowerShell):** install with
  `winget install --id Git.Git -e`, or use the installer at
  [git-scm.com](https://git-scm.com/download/win).
- **macOS:** run `xcode-select --install` for Apple Command Line Tools, or use
  `brew install git` after installing [Homebrew](https://brew.sh/).
- **Linux (Debian/Ubuntu):** run `sudo apt update && sudo apt install git`.
- Verify with `git --version`.

### VS Code and recommended extensions

Install **Visual Studio Code** from [code.visualstudio.com](https://code.visualstudio.com/)
(Windows: `winget install --id Microsoft.VisualStudioCode -e`; macOS:
`brew install --cask visual-studio-code`; Debian/Ubuntu: download Microsoft's
`.deb` package from the website and install with `sudo apt install ./<file>.deb`).
Verify with `code --version` (on macOS, use **Shell Command: Install 'code'
command in PATH** from the Command Palette if needed).

Open the repository folder in VS Code; `.vscode/extensions.json` recommends
Python, Pylance, Ruff, ESLint, Prettier, Tailwind CSS IntelliSense, and SQLite
Viewer. Install any recommended extensions when prompted.

### Python 3.12+

- **Windows:** install Python 3.12 from [python.org](https://www.python.org/downloads/)
  or run `winget install --id Python.Python.3.12 -e`. Select the option to add
  Python to PATH if using the installer. Use the `py` launcher in commands.
- **macOS:** install from python.org or run `brew install python@3.12`.
- **Linux (Debian/Ubuntu):** run
  `sudo apt update && sudo apt install python3 python3-venv python3-pip`.
  Confirm the installed version is at least 3.12 (Django 6.1 needs it).
- Verify with `python --version`; on Windows, also try `py --version`, and on
  Linux/macOS, `python3 --version`.

### Node.js LTS

Install the current LTS release from [nodejs.org](https://nodejs.org/) (Windows:
`winget install --id OpenJS.NodeJS.LTS -e`; macOS:
`brew install node`; Linux users can follow the official Linux installation
instructions linked from nodejs.org). Use Node.js LTS, not an older system
version. Vite 8 needs Node.js `^20.19.0` or `>=22.12.0`; verify with
`node --version` and `npm --version`.

### Optional SQLite command-line tool

SQLite is already included with Python; the CLI is only needed for the command
line inspection steps below.

- **Windows:** install the SQLite command-line tools from
  [sqlite.org/download.html](https://www.sqlite.org/download.html), extract
  `sqlite3.exe`, and add its folder to PATH. If available, `winget install
  SQLite.SQLite` is another option.
- **macOS:** `sqlite3` is normally available; otherwise install it with
  `brew install sqlite`.
- **Linux (Debian/Ubuntu):** `sudo apt update && sudo apt install sqlite3`.
- Verify with `sqlite3 --version`.

## 3. First-time setup

1. Clone the repository and enter it:

   ```sh
   git clone <repository-url>
   cd EduBridge
   ```

   If you were given an already-open workspace instead, run `git init` only if
   it is not already a Git repository.
2. Create and activate a virtual environment from `backend/`:

   **Windows PowerShell**

   ```powershell
   cd backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run
   `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once,
   then activate again. This changes the current user's script policy.

   **macOS / Linux**

   ```sh
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the pinned backend and development packages:

   ```sh
   pip install -r requirements.txt -r requirements-dev.txt
   ```

   On Linux/macOS, steps 2-5 are also one command from the repository root:
   `deploy/setup.sh --dev --seed` (or `make setup`). It creates
   `backend/.venv`, installs the packages, creates `.env` with a generated
   `DJANGO_SECRET_KEY`, creates the database and seeds the demo cohort.

4. Return to the repository root and copy `.env.example` to `.env`:

   ```sh
   cd ..
   ```

   PowerShell: `Copy-Item .env.example .env`; macOS/Linux: `cp .env.example .env`.

   Development needs no further changes. Production (`edubridge.settings.prod`)
   also needs `DJANGO_SECRET_KEY`; `deploy/setup.sh` writes one.

   `LLM_ENABLED=false` and a blank `LLM_API_KEY` are the offline defaults.
   The optional teacher explanation via Claude also needs
   `pip install -r backend/requirements-llm.txt`; everything else works without
   it and without network access.
5. Create the database with the fictional demo cohort (from `backend/`):

   ```sh
   python -m app.seed
   ```

   This creates cohort `DEMO` with students `Demo-01` ... `Demo-12`, each with
   one finished, **simulated** diagnostic. The test page enrols new learners
   in this cohort, so run it before using the UI.
6. Install the frontend packages:

   ```sh
   cd frontend
   npm install
   ```

## 4. Run the application

### Development (two terminals)

Terminal 1, from `backend/` with the virtual environment activated:

```sh
python manage.py runserver 8000
```

Terminal 2, from `frontend/`:

```sh
npm run dev
```

Open the Vite URL printed in the terminal (normally
`http://localhost:5173`). Vite proxies `/api` requests to Django on port 8000,
so no CORS configuration is needed. Swagger is at
`http://localhost:8000/docs`.

### Single-process mode

Build the frontend from `frontend/`, then run the backend from `backend/`:

```sh
npm run build
```

```sh
python manage.py runserver 8000
```

The backend serves `frontend/dist` including SPA routes on port 8000. Build the
frontend again after UI changes.

### Production on a Linux host (no Docker)

The backend runs under Gunicorn (WSGI), started by systemd, optionally behind
Nginx. Paths below assume the checkout is at `/srv/edubridge` and a system
user `edubridge` owns it; adjust the unit file otherwise.

```sh
deploy/setup.sh --frontend                 # venv, packages, .env + secret key, build UI, migrate
deploy/start.sh                            # migrate, collectstatic, Gunicorn on 127.0.0.1:8000
sudo cp deploy/systemd/edubridge.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now edubridge
sudo cp deploy/nginx/edubridge.conf /etc/nginx/sites-available/edubridge   # optional
```

| File | Purpose |
|---|---|
| `deploy/setup.sh` | Creates `backend/.venv` (Python 3.12+), installs `requirements*.txt` (`--dev`, `--llm`), creates `.env` with a `DJANGO_SECRET_KEY`, builds the frontend (`--frontend`), migrates, collects static files, seeds (`--seed`). `--recreate` rebuilds the venv. |
| `deploy/start.sh` | `manage.py migrate` (creates or adopts tables), `manage.py collectstatic`, then `exec gunicorn`. `--check` stops before Gunicorn (systemd `ExecStartPre`). |
| `deploy/gunicorn.conf.py` | Binds `127.0.0.1:8000` (`GUNICORN_BIND`), 2 `gthread` workers x 4 threads, keep-alive, trusts `X-Forwarded-*` from localhost only. |
| `deploy/systemd/edubridge.service` | Runs Gunicorn as `edubridge`, restarts on failure, read-only system except `backend/data` and `backend/staticfiles`. Logs: `journalctl -u edubridge`. |
| `deploy/nginx/edubridge.conf` | Proxies everything to Gunicorn (so API, docs and SPA behave identically), serves the hashed `/assets/` from `backend/staticfiles` with long caching. Add TLS and set `SESSION_COOKIE_SECURE=true`. |
| `Makefile` | `make setup`, `make dev`, `make test`, `make lint`, `make seed`, `make start`. |

Gunicorn alone (without Nginx) serves the API, the docs and the built
frontend on port 8000, exactly like `runserver`.

## 5. SQLite guide

SQLite needs no database server and no separate Python package installation.
The default database is one file at `backend/data/edubridge.db`; the URL in
`.env.example` is `DATABASE_URL=sqlite:///./data/edubridge.db`. Because the
backend commands run from `backend/`, that relative URL points to the
`backend/data/` folder.

The schema is managed by Django migrations. `python manage.py migrate` (also
run automatically when the server starts, by `deploy/start.sh`, and by
`python -m app.seed`) creates missing tables with migration `0001_initial`,
which runs the original schema-version-3 DDL (`backend/app/migrations/schema_v3.sql`).
A database created by the earlier FastAPI/SQLModel backend is adopted as it
is: its tables are recorded as migrated and no row changes; Django only adds
its `django_migrations` bookkeeping table. The schema version is still stored
in SQLite's `PRAGMA user_version`, and if an existing file has another version
the backend refuses to start and tells you to reset it. Every connection
enables `PRAGMA foreign_keys=ON` (so deleting a student cascades, in the
database, to their sessions, answers and skill states) and
`PRAGMA journal_mode=WAL`.

Create the fictional demo cohort (join code `DEMO`, students `Demo-01` to
`Demo-12`) with:

```sh
cd backend
python -m app.seed
```

The command is idempotent: running it again adds nothing. To start over, stop
the backend and run `python -m app.seed --reset`, which deletes
`backend/data/edubridge.db` (and its `-wal`/`-shm` files) before seeding. The
database only ever holds fictional demo data; never commit it.

| Table | Contents |
|---|---|
| `cohort` | `id` (UUID), `name`, unique `join_code`, `region` (country where the group is taught, e.g. `DE`), `created_at` |
| `student` | `id` (UUID), `cohort_id`, `alias`, `age_band` (1-5), `ui_lang`, `created_at`. No names, no origin. |
| `testsession` | `id` (UUID), `student_id`, `status` (`in_progress`/`finished`/`abandoned`), `start_band`, `ui_lang`, `content_version`, `engine_version`, `current_item_id`, `option_order_json`, `question_count`, `started_at`, `finished_at`, `result_json` |
| `answer` | `session_id`, `seq` (unique per session), `item_id`, `item_seed`, `skill_id`, `chosen_option_id`, `numeric_answer`, `is_correct`, `misconception_id`, `response_ms`, `answered_at` |
| `skillstate` | `session_id`, `skill_id` (unique per session), `status`, `confidence`, `n_items`, `n_correct`, `source` (`tested`/`inferred`) |

Inspect the database with any of these options:

1. **`sqlite3` CLI:** install it as described under prerequisites, then run
   `sqlite3 backend/data/edubridge.db` from the repository root. At the prompt,
   try `.tables` and `.schema student`; exit with `.quit`.
2. **DB Browser for SQLite:** download and install
   [DB Browser for SQLite](https://sqlitebrowser.org/dl/), open
   `backend/data/edubridge.db`, then use **Browse Data** or **Execute SQL**.
3. **VS Code SQLite Viewer:** install the recommended SQLite Viewer extension,
   then open `backend/data/edubridge.db` in VS Code.

Example queries (run after `python -m app.seed`):

```sql
SELECT c.join_code, s.alias, s.age_band, s.ui_lang
FROM student s JOIN cohort c ON c.id = s.cohort_id
ORDER BY s.alias;

SELECT s.alias, t.status, t.start_band, t.question_count, t.finished_at
FROM testsession t JOIN student s ON s.id = t.student_id;

SELECT seq, item_id, skill_id, is_correct, misconception_id
FROM answer WHERE session_id = '<session id>' ORDER BY seq;

SELECT skill_id, status, confidence, n_items, n_correct, source
FROM skillstate WHERE session_id = '<session id>' ORDER BY skill_id;
```

## 6. Project structure

| File | Purpose |
|---|---|
| `.gitignore`, `.editorconfig`, `.env.example` | Ignore local artifacts (including the database), standardize editing, and document settings (`DEFAULT_LANG`, `ENGINE_MAX_QUESTIONS`, `CONTENT_DIR`, `LLM_*`, `DJANGO_*`, `FRONTEND_DIST`, `STATIC_ROOT`). |
| `Makefile`, `deploy/` | Native host setup and production run (see section 4). |
| `docs/DJANGO_MIGRATION.md` | How the backend moved from FastAPI to Django and how parity is verified. |
| `.github/copilot-instructions.md` | Project context, scope, stack, and coding guardrails for Copilot. |
| `.vscode/extensions.json`, `.vscode/settings.json` | Recommended extensions and editor defaults. |
| `docs/ARCHITECTURE.md` | System diagram, data flow, and design decisions. |
| `docs/ADAPTIVE_ENGINE.md` | Engine rules, worked example, simulation results (simulated). |
| `docs/CONTENT_GUIDE.md` | Bands, years, items, misconception tagging, language load, translations, generators, resources. |
| `docs/API.md` | Request/response contract with real examples. |
| `docs/CHANGES_FOR_FRONTEND.md` | Every frontend-visible change, for Person B. |
| `docs/DEMO_SCRIPT.md` | Three-minute talk track and demo checklist. |
| `backend/requirements.txt`, `requirements-dev.txt` | Pinned runtime (Django, DRF, Gunicorn, Pydantic) and development Python dependencies. |
| `backend/requirements-llm.txt` | Optional pinned `anthropic` SDK for the teacher explanation. |
| `backend/ruff.toml`, `pytest.ini` | Python lint, format, and test configuration. |
| `backend/data/skills.json` | Skill graph (53 skills, 23 active), `content_version`, metadata. |
| `backend/data/items.json` | Static items with per-language stems/options, option IDs, answer keys. |
| `backend/data/misconceptions.json` | Misconception IDs and descriptions. |
| `backend/data/resources.json` | 131 practice-resource candidates (Serlo, PhET, Khan Academy, Illustrative Mathematics); only `verified` entries are served (85 signed off, see `docs/RESOURCE_REVIEW.md`). |
| `backend/data/seed/edubridge_math_seed.json` | Archived hand-drafted seed the content files were split from. |
| `backend/manage.py` | Django commands: `runserver`, `migrate`, `seed`, `simulate`, `collectstatic`. |
| `backend/edubridge/settings/` | Django settings: `base`, `dev` (`manage.py` default), `prod` (Gunicorn default), `test`. |
| `backend/edubridge/urls.py`, `wsgi.py`, `asgi.py` | Root URL table and server entry points (startup schema check). |
| `backend/app/apps.py`, `startup.py` | Django app config (content validated at startup) and table creation on server start. |
| `backend/app/middleware.py` | `Content-Length`, `HEAD` handling and JSON errors outside the API views. |
| `backend/app/migrations/` | `0001_initial` (original DDL, `schema_v3.sql`). |
| `backend/app/management/commands/` | `migrate` (schema-version guard, adopts old databases), `seed`, `simulate`. |
| `backend/app/config.py` | `.env` and environment-based settings. |
| `backend/app/db.py` | Schema-version check, adoption of existing databases, SQLite helpers. |
| `backend/app/models.py` | Django models for the Cohort, Student, TestSession, Answer, SkillState tables. |
| `backend/app/schemas.py` | Pydantic API contracts (used by the DRF serializers). |
| `backend/app/errors.py` | `ApiError` (status, code, message). |
| `backend/app/i18n.py` | Language negotiation (`?lang=`, `Accept-Language`, fallback) and text lookup. |
| `backend/app/diagnostic.py` | Session service: start, score, idempotent submit, persisted state. |
| `backend/app/presenters.py` | Client-safe payloads (questions, graph state, results, heatmap rows). |
| `backend/app/brief.py` | Tutor session brief: timed blocks, fresh exit-check questions, coaching note. |
| `backend/app/llm.py` | Template teacher explanation; optional Claude rephrasing with fallback. |
| `backend/app/seed.py` | `python -m app.seed [--reset]` / `manage.py seed`: fictional DEMO cohort with simulated sessions. |
| `backend/app/sim.py` | `python -m app.sim`: engine simulation on synthetic learners. |
| `backend/app/api/views/*.py`, `api/urls.py` | DRF views: health, skills, cohorts, students, sessions, deprecated teacher redirect. |
| `backend/app/api/serializers.py`, `params.py`, `request.py` | Request validation with the Pydantic contracts (same rules and error texts as before). |
| `backend/app/api/exceptions.py`, `renderers.py`, `cookies.py` | Shared error shape, JSON rendering, session cookie. |
| `backend/app/web/` | Built-frontend serving with SPA fallback, `/docs` `/redoc` `/openapi.json`, unmatched-URL rules. |
| `backend/app/engine/graph.py` | Topological order, prerequisites/dependents, depth. |
| `backend/app/engine/adaptive.py` | Versioned adaptive rules (v1, v2), skill states, root causes, result JSON. |
| `backend/app/engine/planner.py` | Recovery plan with reasons, misconceptions, resources. |
| `backend/app/content/loader.py` | Loads and validates all content files at startup. |
| `backend/app/content/models.py` | Typed content records. |
| `backend/app/content/numbers.py` | Exact number parsing (`,`/`.`) and per-language formatting. |
| `backend/app/content/registry.py` | Generator registry and reproducible generated items. |
| `backend/app/content/stamp.py` | `python -m app.content.stamp`: refresh `content_version`. |
| `backend/app/content/generators/*.py` | Generators for all 23 active skills; distractors from named buggy procedures. |
| `backend/tests/` | Content, generators, engine, simulation, database, API flow, LLM, health, startup, HTTP edge cases. |
| `backend/tests/parity/` | Recorded FastAPI traffic (`golden/`) replayed against Django; must stay byte-identical. |
| `frontend/package.json`, `package-lock.json` | Pinned JavaScript dependencies and reproducible dependency lock. |
| `frontend/vite.config.ts` | Vite plugins, development port, and `/api` proxy. |
| `frontend/tsconfig*.json` | TypeScript project and compiler settings. |
| `frontend/eslint.config.js`, `.prettierrc.json` | JavaScript lint and formatting rules. |
| `frontend/index.html` | Vite browser entrypoint. |
| `frontend/src/main.tsx`, `App.tsx`, `index.css`, `vite-env.d.ts` | React bootstrap, routes/navigation, Tailwind base styles, and Vite asset types. |
| `frontend/src/api/client.ts`, `types.ts` | Plain fetch wrapper and mirrored API contracts. |
| `frontend/src/components/SkillGraph.tsx` | Fetched graph displayed with React Flow and dagre. |
| `frontend/src/components/QuestionCard.tsx` | Client-safe question; submits option IDs; labels machine translations. |
| `frontend/src/components/ProfileBars.tsx` | Skill states with heuristic confidence (tutor view). |
| `frontend/src/components/ClassHeatmap.tsx` | Learner-by-skill status heatmap; simulated rows labelled. |
| `frontend/src/components/PlanList.tsx` | Recovery-plan list with reasons and observed errors. |
| `frontend/src/pages/HomePage.tsx` | Project introduction and fetched graph. |
| `frontend/src/pages/TestPage.tsx` | Diagnostic for a pseudonymous learner in the DEMO cohort. |
| `frontend/src/pages/ResultPage.tsx` | Tutor result and recovery plan. |
| `frontend/src/pages/TeacherPage.tsx` | DEMO cohort heatmap (simulated answers). |
| `frontend/src/lib/skillStateColors.ts` | Graph-state color mapping. |

## 7. API summary

Full request/response examples are in [docs/API.md](docs/API.md). Errors are
always `{"error": {"code", "message"}}`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Status, content and engine version, active skill/item counts |
| `GET` | `/api/skills?band=&active=&lang=` | Skill graph with names in the requested language |
| `GET` | `/api/skills/{id}/resources?lang=` | Verified practice resources (none curated yet) |
| `POST` | `/api/cohorts` | Create a cohort with a join code |
| `POST` | `/api/cohorts/{code}/students` | Enrol a pseudonymous student (alias, age band, UI language) |
| `GET` | `/api/cohorts/{code}/heatmap` | Student x skill status from the latest finished sessions |
| `DELETE` | `/api/students/{id}` | Delete a student with all sessions, answers and states |
| `POST` | `/api/sessions` | Start a diagnostic; returns the first question |
| `POST` | `/api/sessions/{id}/answers` | Submit an option ID or number; returns the next question |
| `GET` | `/api/sessions/{id}/result` | Tutor result: root causes, plan, misconceptions |
| `GET` | `/api/sessions/{id}/next-steps` | Student view: what to practise next, no scores |
| `GET` | `/api/sessions/{id}/brief?minutes=` | Tutor: timed plan for the next session with exit check |
| `GET` | `/api/teacher/class` | Deprecated: redirects to the DEMO heatmap |

Student-facing responses never contain answer keys, correctness or
misconception IDs.

## 8. Team workflow

- **Person A:** `backend/`, engine, content files, and backend contract.
- **Person B:** `frontend/`, React flows, and presentation.
- Suggested branches: `feature/backend-content-db`, `feature/skill-graph-ui`,
  `docs/demo-script`, or `fix/<short-description>`.
- Use short conventional commit messages, e.g. `feat(api): add session
  route`, `docs: clarify local setup`, `fix(ui): handle empty graph`.
- Agree on any contract change before implementation. Update
  `backend/app/schemas.py`, `frontend/src/api/types.ts`, and `docs/API.md` in
  the same commit, then notify the other developer.
- Keep shared dependencies and integration changes small; coordinate the
  `/api` contract rather than editing the other person's feature files.

## 9. Testing and linting

Run backend commands in `backend/` with its virtual environment activated:

```sh
pytest
ruff check
ruff format --check .
```

`pytest` includes `tests/parity`: 522 requests recorded from the FastAPI
backend before the Django migration are replayed against Django, and every
status code, header, body and database row must match. A deliberate API change
must update `app/schemas.py`, `frontend/src/api/types.ts`, `docs/API.md`,
`app/api/static_docs/openapi.json` and the recording
(`python -m tests.parity.run --variant nodist --record`, then `--variant dist`).

After editing any file in `backend/data/` (except `resources.json`), refresh
the content version or the backend will refuse to start:

```sh
python -m app.content.stamp
```

Engine metrics on synthetic learners (SIMULATED, not results with children):

```sh
python -m app.sim --n 500 --seed 1
```

Run frontend commands in `frontend/`:

```sh
npm run lint
npm run build
```

## 10. Troubleshooting

- **Port already in use:** stop the old process or choose another port
  (`python manage.py runserver 8001`, or `GUNICORN_BIND`);
  for Vite, change the configured port in `frontend/vite.config.ts`. Keep the
  Vite proxy target aligned with the backend port.
- **Virtual environment not activated:** activate it again and verify the
  terminal prompt or run `python -m pip --version`. Use the platform-specific
  commands in setup; PowerShell may need the execution-policy command above.
- **API request/CORS issue:** run the backend on `:8000` and Vite on `:5173`; use the
  Vite URL in development so `/api` is proxied. Do not browse the frontend at
  the API root while using Vite.
- **`ModuleNotFoundError`:** check that the environment is active, dependencies
  are installed, and `manage.py` is run from `backend/`.
- **"Database schema version ... != 3" at startup:** the local database was
  created by an older version. It only holds demo data: stop the backend and
  run `python -m app.seed --reset`.
- **"Content validation failed" at startup:** the message lists every broken
  rule in `backend/data/`; fix them (and run `python -m app.content.stamp` if
  only the hash is stale).
- **SQLite “database is locked”:** close extra app/test processes and retry.
  WAL mode lets the Gunicorn workers read in parallel; writes are short and
  serialized. Keep `GUNICORN_WORKERS` small.
- **"Set DJANGO_SECRET_KEY" at startup:** production settings need it; run
  `deploy/setup.sh` or add `DJANGO_SECRET_KEY=<random text>` to `.env`.
- **systemd service fails to start:** `journalctl -u edubridge -n 50`; check
  the paths and `User=` in the unit and that `backend/data` is writable.
- **Unsupported Node version:** install the current Node.js LTS release, then
  verify `node --version` and rerun `npm install`.

## 11. Roadmap, out of scope, privacy, and demo checklist

**Implemented:** content files with startup validation (23 active skills, 25
static items, 13 generators), German and Ukrainian machine translations
(labelled as such), the adaptive engine and planner, persisted sessions, the
API, the simulation harness, and a fictional demo cohort with simulated
sessions.

**Not yet done / honest gaps:**

- No result with real children exists. Every number in the docs and demo comes
  from `python -m app.sim` on synthetic learners and is labelled
  *SIMULATED, not results with children*.
- The skill graph, items and engine thresholds need review by a maths teacher;
  translations need native-speaker review.
- `backend/data/resources.json`: 85 of 131 resources are signed off by a person (the first pick per skill, audience and language); the other 46 are unverified alternatives (`docs/RESOURCE_REVIEW.md`).
- The frontend does not yet draw item visuals (dots, shaded parts), so a few
  questions cannot be answered in the UI; see `docs/CHANGES_FOR_FRONTEND.md`.
- Bands 4-5 (years 7-10) have no active skills yet.

**Explicitly out of scope:** login/accounts, multiple subjects, full UI
localization (content-level multilingual items are in scope: `en` and `de`
required, other languages optional and machine-translated until reviewed),
progress tracking over time, a mobile app, and gamification.

**Privacy:** the database only ever holds fictional data. A student is an
alias, an age band and a UI language; there are no fields for names, contact
details, nationality or origin, and `DELETE /api/students/{id}` removes a
student with all their sessions, answers and skill states. Without accounts,
the browser remembers its latest diagnostic in one functional cookie that
holds only the session ID (24 h by default); `DELETE /api/sessions/current`
forgets it on a shared device. The optional LLM
only receives skill names, short translated misconception summaries and counts. A real
deployment with children would need a GDPR review (data protection impact
assessment), guardian consent, authentication, and an agreed retention
policy before any use.

Before presenting:

- [ ] From a fresh clone: install, `python -m app.seed`, run backend and
  frontend; check `/api/health` and `/docs`.
- [ ] Run one diagnostic on the test page and open its result.
- [ ] Open the teacher view and point out the "simulated" labels.
- [ ] Test without an API key and without internet after setup.
- [ ] Keep a short backup demo video in case the live demo fails.
- [ ] Quote simulation numbers only with the label "simulated, not results with
  children"; never present demo-cohort results as real learner outcomes.
