# API contract

Base prefix: `/api`. During development, Vite forwards these paths to FastAPI.
Swagger/OpenAPI is available at `/docs`.

All fields and shapes are declared in `backend/app/schemas.py` and mirrored in
`frontend/src/api/types.ts`. Session and teacher responses below are clearly
marked mock data. **A `Question` never contains a correct answer.** The server
will score responses when the diagnostic engine is implemented.

> **Contract change checklist:** any change to `backend/app/schemas.py` must
> update `frontend/src/api/types.ts` and this file in the same commit.

Errors use FastAPI's shape, `{"detail": string | [{"msg": string, ...}]}`; the
frontend client (`frontend/src/api/client.ts`) shows `detail` to the user. A
missing session should return **404**. Numeric answers are sent as strings
(e.g. `"4"`), so server-side scoring must parse and trim them.

## Health

`GET /api/health`

```json
{"status": "ok"}
```

## Skills

`GET /api/skills`

```json
{
  "skills": [
    {
      "id": "addition",
      "name": "Whole-number addition",
      "description": "Combine whole-number quantities.",
      "domain": "whole-number arithmetic",
      "prerequisites": []
    }
  ]
}
```

The source is `backend/data/skills.json`; this starter has four placeholder
skills.

## Start a session

`POST /api/sessions`

Request:

```json
{"student_name": "Demo learner"}
```

Response:

```json
{
  "session_id": "generated-uuid",
  "first_question": {
    "id": "mock-q1",
    "skill_id": "addition",
    "prompt": "MOCK: What is 2 + 2?",
    "type": "numeric",
    "options": null
  }
}
```

## Submit an answer

`POST /api/sessions/{id}/answers`

Request:

```json
{"question_id": "mock-q1", "answer": 4}
```

Response:

```json
{
  "correct": true,
  "finished": false,
  "next_question": {
    "id": "mock-q2",
    "skill_id": "addition",
    "prompt": "MOCK: What is 3 + 4?",
    "type": "numeric",
    "options": null
  },
  "graph_state": {
    "addition": "mastered",
    "subtraction": "probing",
    "multiplication": "unknown",
    "division": "unknown"
  }
}
```

The current result is fixed mock data. Do not infer that the provided answer was
actually checked. Submitting the returned `mock-q2` question ID returns
`finished: true` and `next_question: null` to demonstrate the final UI state.

## Get a result

`GET /api/sessions/{id}/result`

Response:

```json
{
  "profile": [
    {"skill_id": "addition", "name": "Whole-number addition", "mastery_pct": 100}
  ],
  "root_causes": ["division"],
  "explanation": "MOCK: Division is the current practice priority.",
  "plan": [
    {
      "step": 1,
      "skill_id": "division",
      "title": "MOCK: Practice whole-number division",
      "practice_items": [
        {
          "id": "mock-practice-1",
          "skill_id": "addition",
          "prompt": "MOCK: Share 12 objects into 3 groups.",
          "type": "numeric",
          "options": null
        }
      ]
    }
  ]
}
```

The profile and plan are intentionally illustrative mocks, not computed
diagnostic results.

## Teacher class

`GET /api/teacher/class`

Response:

```json
{
  "skills": [],
  "students": [
    {
      "id": "demo-ada",
      "name": "MOCK: Ada",
      "mastery": {"addition": 100, "division": 30},
      "top_gap": "division"
    }
  ]
}
```

The actual mock includes the four skill definitions and two fictional learners.

## Question and state types

```text
Question = {
  id: string,
  skill_id: string,
  prompt: string,
  type: "numeric" | "multiple_choice",
  options?: string[] | null
}
SkillState = "mastered" | "gap" | "probing" | "unknown"
```

There is deliberately no `answer` field on a question. Optional `options` is
for multiple-choice prompts; numeric prompts need not include it.
