# EduBridge project instructions

EduBridge is a hackaTUM 2026, IMC Trading Charity Challenge starter project. It helps tutors identify foundational math gaps for children whose education was interrupted, and proposes a recovery path. The project is intended to save operational time for educators and demonstrate social impact; judging covers technical solution, reach/depth of impact, and presentation.

## Stack and ownership

- Backend: Python 3.12+, Django 6.1 + Django REST Framework, Pydantic v2 (API contracts), SQLite via the Django ORM, Gunicorn/systemd on the host (no Docker), pytest/httpx, and Ruff.
- Frontend: React, TypeScript, Vite, Tailwind CSS, React Router, `@xyflow/react`, and dagre.
- Person A owns `backend/` and skill/question content; Person B owns `frontend/`. Coordinate API changes by changing `backend/app/schemas.py`, `frontend/src/api/types.ts`, and `docs/API.md` together.
- Keep API paths under `/api`; Vite proxies them to Django during development. Django serves the built SPA in single-process mode.
- API behavior is pinned by `backend/tests/parity` (responses recorded from the former FastAPI backend). Do not re-record it unless an API change is intended and mirrored in `schemas.py`, `types.ts`, `docs/API.md` and `app/api/static_docs/openapi.json`.
- Schema changes go through Django migrations in `backend/app/migrations/`; bump `SCHEMA_VERSION` in `app/db.py` only with a migration that stamps it.

## Scope and conventions

- The adaptive engine (`backend/app/engine/`), question generators, session service and API are implemented. Rules are documented in `docs/ADAPTIVE_ENGINE.md`; change them only deliberately and bump `ENGINE_VERSION` when you do.
- Content lives in versioned JSON under `backend/data/` (skills, items, misconceptions, resources) and is validated at startup; run `python -m app.content.stamp` after editing it. Do not move content into the database.
- Never send answer keys, correctness or misconception IDs to student-facing responses. Correct answers are computed in Python (integers or `Fraction`), never by an LLM. The optional teacher explanation must keep its offline template fallback.
- Label simulated or machine-translated material as such in code, API, docs and UI. Do not invent URLs, statistics or results.
- No real personal data: students are aliases with an age band and UI language.
- Keep dependencies pinned and minimal. Content-level multilingual items are in scope; do not add authentication, full UI localization, progress tracking, mobile UI, gamification, or Docker unless the project scope changes.
- Add purpose/input/output/error docstrings to Python modules, classes, and functions; give each TS component a concise JSDoc header.
