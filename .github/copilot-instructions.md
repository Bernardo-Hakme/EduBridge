# EduBridge project instructions

EduBridge is a hackaTUM 2026, IMC Trading Charity Challenge starter project. It helps tutors identify foundational math gaps for children whose education was interrupted, and proposes a recovery path. The project is intended to save operational time for educators and demonstrate social impact; judging covers technical solution, reach/depth of impact, and presentation.

## Stack and ownership

- Backend: Python 3.11+, FastAPI, Pydantic v2, SQLModel, SQLite, pytest/httpx, and Ruff.
- Frontend: React, TypeScript, Vite, Tailwind CSS, React Router, `@xyflow/react`, and dagre.
- Person A owns `backend/` and skill/question content; Person B owns `frontend/`. Coordinate API changes by changing `backend/app/schemas.py`, `frontend/src/api/types.ts`, and `docs/API.md` together.
- Keep API paths under `/api`; Vite proxies them to FastAPI during development. FastAPI serves the built SPA in single-process mode.

## Scope and conventions

- This repository is a boilerplate: do not implement the adaptive algorithm, mastery computation, recovery planner, or question-bank logic. Keep such domain functions typed, documented stubs that raise `NotImplementedError`, with `TODO(owner A/B):` markers.
- Mock route responses and the single-digit addition example are the only intentional behavior beyond wiring. Mark mock/example behavior clearly.
- The versioned `backend/data/skills.json` file is the skill graph source of truth; do not move it into the database.
- Never send correct answers to the client. Never use an LLM to produce question answers. Optional teacher explanations must have a hard-coded fallback and must not be needed to run the application.
- Keep dependencies pinned and minimal. Do not add authentication, multi-language UI, progress tracking, mobile UI, gamification, or Docker unless the project scope changes.
- Add purpose/input/output/error docstrings to Python modules, classes, and functions; give each TS component a concise JSDoc header.
