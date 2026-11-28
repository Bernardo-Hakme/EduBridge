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
  Learner[Student / tutor] --> UI[React + TypeScript UI]
  UI -->|fetch /api| API[FastAPI mock API]
  API --> Graph[skills.json source of truth]
  API --> DB[(SQLite via SQLModel)]
  Engine[SecondChance engine stubs] -. future diagnostic logic .-> API
  UI -->|React Flow + dagre| GraphView[Skill DAG visualization]
  Teacher[Teacher view] --> UI
  OptionalLLM[Optional teacher explanation] -. fallback works offline .-> API
```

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

### Python 3.11+

- **Windows:** install Python 3.12 from [python.org](https://www.python.org/downloads/)
  or run `winget install --id Python.Python.3.12 -e`. Select the option to add
  Python to PATH if using the installer. Use the `py` launcher in commands.
- **macOS:** install from python.org or run `brew install python@3.12`.
- **Linux (Debian/Ubuntu):** run
  `sudo apt update && sudo apt install python3 python3-venv python3-pip`.
  Confirm the installed version is at least 3.11.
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

4. Return to the repository root and copy `.env.example` to `.env`:

   ```sh
   cd ..
   ```

   PowerShell: `Copy-Item .env.example .env`; macOS/Linux: `cp .env.example .env`.

   `LLM_ENABLED=false` and a blank `LLM_API_KEY` are the offline defaults.
5. Install the frontend packages:

   ```sh
   cd frontend
   npm install
   ```

## 4. Run the application

### Development (two terminals)

Terminal 1, from `backend/` with the virtual environment activated:

```sh
uvicorn app.main:app --reload --port 8000
```

Terminal 2, from `frontend/`:

```sh
npm run dev
```

Open the Vite URL printed in the terminal (normally
`http://localhost:5173`). Vite proxies `/api` requests to FastAPI on port 8000,
so no CORS configuration is needed. Swagger is at
`http://localhost:8000/docs`.

### Single-process mode

Build the frontend from `frontend/`, then run FastAPI from `backend/`:

```sh
npm run build
```

```sh
uvicorn app.main:app --port 8000
```

FastAPI serves `frontend/dist` including SPA routes on port 8000. Build the
frontend again after UI changes.

## 5. SQLite guide

SQLite needs no database server and no separate Python package installation.
The default database is one file at `backend/data/edubridge.db`; the URL in
`.env.example` is `DATABASE_URL=sqlite:///./data/edubridge.db`. Because the
backend commands run from `backend/`, that relative URL points to the
`backend/data/` folder.

At application startup `SQLModel.metadata.create_all()` creates any missing
tables. There are no migrations: the schema version is stored in SQLite's
`PRAGMA user_version`, and if an existing file has another version the backend
refuses to start and tells you to reset it. Every connection enables
`PRAGMA foreign_keys=ON` (so deleting a student cascades to their sessions,
answers and skill states) and `PRAGMA journal_mode=WAL`. For SQLite,
`connect_args={"check_same_thread": False}` lets FastAPI's request handling use
a connection across the thread boundaries in its execution model.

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
| `cohort` | `id` (UUID), `name`, unique `join_code`, `created_at` |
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
| `.gitignore`, `.editorconfig`, `.env.example` | Ignore local artifacts, standardize editing, and document local settings. |
| `.github/copilot-instructions.md` | Project context, scope, stack, and coding guardrails for Copilot. |
| `.vscode/extensions.json`, `.vscode/settings.json` | Recommended extensions and editor defaults. |
| `docs/ARCHITECTURE.md` | System diagram, data flow, and design decisions. |
| `docs/ADAPTIVE_ENGINE.md` | Plain-language diagnostic rules and worked example. |
| `docs/CONTENT_GUIDE.md` | Skill DAG and question template authoring guide. |
| `docs/API.md` | Request/response contract and mock examples. |
| `docs/DEMO_SCRIPT.md` | Three-minute talk track and demo checklist. |
| `backend/requirements.txt`, `requirements-dev.txt` | Pinned runtime and development Python dependencies. |
| `backend/ruff.toml`, `pytest.ini` | Python lint, format, and test configuration. |
| `backend/data/skills.json` | Version-controlled four-node placeholder skill graph. |
| `backend/app/__init__.py` | Backend package marker. |
| `backend/app/main.py` | FastAPI factory, routers, startup lifecycle, and optional SPA serving. |
| `backend/app/config.py` | `.env` and environment-based settings. |
| `backend/app/db.py` | SQLite engine, session dependency, and table creation. |
| `backend/app/models.py` | SQLModel student, session, answer, and mastery tables. |
| `backend/app/schemas.py` | Pydantic API contracts. |
| `backend/app/llm.py`, `seed.py` | Optional explanation fallback and fictional-data seed stub. |
| `backend/app/routers/__init__.py` | Router package marker. |
| `backend/app/routers/health.py` | Health endpoint. |
| `backend/app/routers/skills.py` | Skills JSON endpoint. |
| `backend/app/routers/sessions.py` | Mock session, answer, and result endpoints. |
| `backend/app/routers/teacher.py` | Mock class heatmap endpoint. |
| `backend/app/engine/__init__.py` | Engine package marker. |
| `backend/app/engine/graph.py` | Typed topological-order stub. |
| `backend/app/engine/adaptive.py` | Typed skill-selection, mastery, and question stubs. |
| `backend/app/engine/planner.py` | Typed recovery-plan stub. |
| `backend/app/content/__init__.py`, `generators/__init__.py` | Content package markers. |
| `backend/app/content/loader.py` | Validates and loads `skills.json`. |
| `backend/app/content/registry.py` | Skill-to-generator registry. |
| `backend/app/content/generators/example_addition.py` | Single-digit addition registry example only. |
| `backend/tests/test_health.py`, `test_api_contract.py` | Health and mock API smoke tests. |
| `frontend/package.json`, `package-lock.json` | Pinned JavaScript dependencies and reproducible dependency lock. |
| `frontend/vite.config.ts` | Vite plugins, development port, and `/api` proxy. |
| `frontend/tsconfig*.json` | TypeScript project and compiler settings. |
| `frontend/eslint.config.js`, `.prettierrc.json` | JavaScript lint and formatting rules. |
| `frontend/index.html` | Vite browser entrypoint. |
| `frontend/src/main.tsx`, `App.tsx`, `index.css`, `vite-env.d.ts` | React bootstrap, routes/navigation, Tailwind base styles, and Vite asset types. |
| `frontend/src/api/client.ts`, `types.ts` | Plain fetch wrapper and mirrored API contracts. |
| `frontend/src/components/SkillGraph.tsx` | Fetched graph displayed with React Flow and dagre. |
| `frontend/src/components/QuestionCard.tsx` | Client-safe prompt and answer input. |
| `frontend/src/components/ProfileBars.tsx` | Mastery percentage bars. |
| `frontend/src/components/ClassHeatmap.tsx` | Learner-by-skill mock heatmap. |
| `frontend/src/components/PlanList.tsx` | Recovery-plan list. |
| `frontend/src/pages/HomePage.tsx` | Project introduction and fetched graph. |
| `frontend/src/pages/TestPage.tsx` | Mock diagnostic interaction and live graph state. |
| `frontend/src/pages/ResultPage.tsx` | Mock learner profile and plan. |
| `frontend/src/pages/TeacherPage.tsx` | Mock teacher class dashboard. |
| `frontend/src/lib/skillStateColors.ts` | Graph-state color mapping. |

## 7. API summary

All responses below are starter mocks except health and the loaded skills list.
Full request/response examples are in [docs/API.md](docs/API.md).

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Process health |
| `GET` | `/api/skills` | Versioned skill DAG |
| `POST` | `/api/sessions` | Start a mock learner session |
| `POST` | `/api/sessions/{id}/answers` | Submit a mock answer and graph state |
| `GET` | `/api/sessions/{id}/result` | Sample profile, root cause, and plan |
| `GET` | `/api/teacher/class` | Sample student-by-skill heatmap data |

Question answer keys are never part of API schemas or client responses.

## 8. Team workflow

- **Person A:** `backend/`, engine stubs, graph content, and backend contract.
- **Person B:** `frontend/`, React flows, and presentation.
- Suggested branches: `feature/backend-engine-stub`, `feature/skill-graph-ui`,
  `docs/demo-script`, or `fix/<short-description>`.
- Use short conventional commit messages, e.g. `feat(api): add mock session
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

Run frontend commands in `frontend/`:

```sh
npm run lint
npm run build
```

## 10. Troubleshooting

- **Port already in use:** stop the old process or choose another Uvicorn port;
  for Vite, change the configured port in `frontend/vite.config.ts`. Keep the
  Vite proxy target aligned with the backend port.
- **Virtual environment not activated:** activate it again and verify the
  terminal prompt or run `python -m pip --version`. Use the platform-specific
  commands in setup; PowerShell may need the execution-policy command above.
- **API request/CORS issue:** run FastAPI on `:8000` and Vite on `:5173`; use the
  Vite URL in development so `/api` is proxied. Do not browse the frontend at
  the API root while using Vite.
- **`ModuleNotFoundError`:** check that the environment is active, dependencies
  are installed, and Uvicorn is launched from `backend/`.
- **SQLite “database is locked”:** close extra app/test processes, avoid writing
  the same file from multiple workers, and retry. This starter is intended to
  run as one local process.
- **Unsupported Node version:** install the current Node.js LTS release, then
  verify `node --version` and rerun `npm install`.

## 11. Roadmap, out of scope, and demo checklist

**Boilerplate only:** the adaptive algorithm, mastery inference, root-cause
computation, recovery planning, and most question generators are typed TODO
stubs. The API routes use visible mock data; the single-digit addition
generator is marked `EXAMPLE ONLY`. The skills file intentionally contains
only four placeholder skills.

**Roadmap, not this hackathon starter:** expand the math DAG to around 20–25
skills across arithmetic, division, fractions, ratios, proportions, and
percentages; implement and validate the diagnostic engine; author parametrized
questions whose answers are computed in Python; persist diagnostic results;
and optionally add a teacher-facing explanation with an offline fallback.

**Explicitly out of scope:** login/accounts, multiple subjects, multilingual
UI, progress tracking over time, a mobile app, and gamification. These are not
part of the demo build.

Before presenting:

- [ ] Run backend and frontend from a fresh environment; check `/docs`.
- [ ] Confirm the home page fetches and displays all four graph placeholders.
- [ ] Exercise the clearly marked mock diagnostic and teacher heatmap.
- [ ] Test without an API key and, where possible, without internet after setup.
- [ ] Keep a short backup demo video in case the live demo fails.
- [ ] Replace TODO placeholders in the pitch/demo script with actual results;
  do not present mock responses as implemented learning outcomes.
