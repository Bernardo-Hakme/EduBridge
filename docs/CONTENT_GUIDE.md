# Content authoring guide

## Skill graph source of truth

Edit `backend/data/skills.json`; it is versioned content, not database state.
The starter contains exactly four placeholders. Expand toward roughly 20–25
math skills covering whole-number arithmetic, division, fractions, equivalent
fractions, fraction operations, ratios, proportions, and percentages.

Each item has this shape:

```json
{
  "id": "division",
  "name": "Whole-number division",
  "description": "Split a whole-number quantity into equal groups.",
  "domain": "whole-number arithmetic",
  "prerequisites": ["subtraction", "multiplication"]
}
```

Use stable, unique, lowercase IDs. Every prerequisite must name an existing
skill, and the complete graph must be a DAG. Check that the prerequisite order
matches a plausible learning progression; the engine's topological planner
depends on it. Keep learner-specific mastery out of this file.

## Question templates

Question generator functions are registered by skill in
`backend/app/content/registry.py`. The `example_addition.py` module is marked
**EXAMPLE ONLY** and demonstrates one generator returning a prompt and a
server-side answer. It is not a production question bank.

Future templates should:

- use bounded parameters and calculate the expected answer in Python;
- return a unique question ID, skill ID, prompt, type, optional options, and a
  server-only expected answer;
- avoid ambiguous wording, locale assumptions, and accidental division by
  zero;
- be deterministic under explicit test parameters where practical;
- keep the answer key out of `Question` and every response sent to a client;
- never ask an LLM to write or compute the correct answer.

Future validation should cover minimum/maximum parameters, negative values if
supported, zero, fractions/rounding where relevant, and malformed choices.

## Contract and review

An API-visible content change should update
`backend/app/schemas.py`, `frontend/src/api/types.ts`, and `docs/API.md` in the
same commit when contract shapes change. Add or revise focused tests alongside
real engine/generator behavior; current engine methods intentionally remain
stubs.
