# Architecture

## Context

EduBridge is a hackaTUM 2026 / IMC Trading Charity Challenge starter project.
It aims to save tutors time when identifying foundational math gaps for
learners affected by interrupted education. The intended impact is to help
educators target support; judging includes technical solution, impact (reach
and depth), and presentation.

## System diagram

```mermaid
flowchart TD
  Browser[React + TypeScript browser app]
  Vite[Vite dev server :5173]
  FastAPI[FastAPI :8000]
  SkillData[backend/data/skills.json]
  SQL[(SQLite / SQLModel)]
  Engine[SecondChance diagnostic and planner stubs]
  LLM[Optional teacher explanation]

  Browser -->|/api requests| Vite
  Vite -->|proxy /api| FastAPI
  FastAPI --> SkillData
  FastAPI -. future persistence .-> SQL
  Engine -. future integration .-> FastAPI
  FastAPI -. optional; fallback available .-> LLM
  Browser -->|React Flow + dagre graph| SkillData
  Production[Built frontend/dist]
  FastAPI -->|StaticFiles + SPA fallback| Production
```

## Data flow

1. `GET /api/skills` reads and validates the version-controlled JSON graph.
   The graph is the source of truth, not a database table.
2. The browser builds a left-to-right graph with dagre and renders it using
   React Flow. Colors represent `mastered`, `gap`, `probing`, and `unknown`.
3. The current session, answer, result, and class endpoints return visible
   `MOCK` response data so frontend and backend work can proceed independently.
4. SQLModel tables and SQLite connection wiring are ready for a future
   persistence layer; mock routes do not claim to implement that workflow.
5. The diagnostic engine, recovery planner, seed workflow, and optional LLM
   provider integration are stubs. The application does not need an API key or
   network access at runtime.

## Design decisions

- **Parallel ownership:** Person A owns backend, engine, and content; Person B
  owns frontend. Contract changes should update `schemas.py`, `types.ts`, and
  `API.md` together.
- **One local deployment:** Vite proxies `/api` in development. In production,
  FastAPI serves the built SPA, avoiding a second process and CORS setup.
- **No answer keys in API types:** request/response schemas define only prompt
  data; answers are checked by the server when the engine is implemented.
- **Versioned graph:** `backend/data/skills.json` is reviewed and changed in
  Git, independently from learner-specific database records.
- **Offline-first starter:** all route mocks work locally and the LLM is off by
  default with a fixed fallback.
