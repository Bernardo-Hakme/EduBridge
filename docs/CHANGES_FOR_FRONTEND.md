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
