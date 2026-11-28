# Three-minute demo script

> Replace each bracketed item with verified project results. This starter's API
> responses are mocks; label them honestly during the demo.

## 0:00–0:35 — The need

**TODO: Presenter A** — Introduce a learner whose education was interrupted and
who is struggling with a classroom-level math topic. Explain that the tutor may
not know which foundational skill is missing. Avoid presenting a fictional
learner as a real case.

## 0:35–1:05 — The impact

Explain the educator-centered approach: help tutors direct their limited time
toward the right skill rather than replacing their judgment. Connect to
hackaTUM's Charity Challenge and the sponsored organizations' work in education
and literacy. **TODO:** Insert a verified reach/depth impact hypothesis and the
partner or user feedback supporting it.

## 1:05–2:20 — Live demo

1. Open the home page and point out that the skill graph is fetched from
   `/api/skills`.
2. Open **Try diagnostic**, enter a clearly fictional learner name, and start.
3. Submit an example response; point out that the API returns a graph-state
   update and no correct-answer field.
4. Show the profile/recovery-plan page and teacher heatmap. State plainly that
   those diagnostic responses are mocks in this starter.
5. **TODO:** Replace these steps with the implemented five-minute diagnostic
   flow after the engine is built.

## 2:20–3:00 — Close

Summarize how a validated diagnostic could help identify a root-cause skill and
give the tutor a next practice step. **TODO:** Add measured test results, an
impact metric, known limitations, and the next step for the charity partner.

## Demo readiness checklist

- [ ] Confirm `/api/health`, `/api/skills`, and `/docs` work before presenting.
- [ ] Verify the graph renders from the API and graph states change on a mock
  answer.
- [ ] Run without an LLM key; the app must have a usable fallback and should
  work offline once packages are installed.
- [ ] Use only fictional learner information in the demo.
- [ ] Prepare a backup recording and screenshots in case the live demo fails.
- [ ] Distinguish current mock behavior from implemented behavior in narration.
