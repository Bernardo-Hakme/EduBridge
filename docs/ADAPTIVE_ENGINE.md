# SecondChance adaptive engine specification

> Specification only: engine functions currently raise `NotImplementedError`.
> Do not treat the mock route results as an implementation of these rules.

## Skill-state values

Every graph node should have one state:

- `mastered`: evidence supports the skill and its prerequisites.
- `gap`: a question for the skill was answered incorrectly.
- `probing`: this skill is selected for diagnosis or is waiting for a probe.
- `unknown`: no evidence has been gathered yet.

The API enum in `backend/app/schemas.py` is the canonical spelling. Unspecified
states are `unknown` in the UI.

## Inference rules

1. Start a diagnostic at a configurable mid-level skill near the student's
   expected learning target; never assume the learner's age uniquely determines
   their skill level.
2. On a correct answer for skill `S`, mark `S` mastered. Also mark every
   transitive prerequisite of `S` mastered, because the starter's diagnostic
   assumption is that success demonstrates those foundations. Do not infer
   mastery of dependent skills.
3. On an incorrect answer for `S`, mark `S` as a gap and leave its prerequisites
   unproven. Select the most relevant prerequisite that remains unknown, mark
   it `probing`, and ask a question there.
4. If a probe succeeds, mark that prerequisite and its prerequisites mastered,
   then return to the nearest unresolved dependent skill where useful. If a
   probe fails, mark that prerequisite a gap and continue downward.
5. Only server-side scoring may use a correct answer. The client receives the
   prompt and options only; do not expose an answer or answer-derived metadata
   in the question payload.

## Next skill selection

Choose the initial target as a mid-level node in the selected learning path.
After a correct response, continue at the next unresolved skill on that path.
After an incorrect response, traverse that skill's prerequisite subgraph
downward and probe the closest prerequisite that is still `unknown`. If all
prerequisites are known, move to the next unresolved skill in the path. Resolve
ties deterministically (for example, skill-file order). A graph with missing
prerequisites, duplicate IDs, or cycles is invalid and should fail validation
before a session begins.

## Stopping condition

Stop when the target skill and relevant prerequisite chain have been assessed
or inferred, when all candidate skills in the selected path are resolved, or
when the session reaches its time/question budget. Target about 5 minutes and
10–15 questions; do not ask redundant questions for mastered prerequisite
chains. On stop, return a final profile and plan. An exhausted budget should
preserve unknown states rather than falsely mark them as gaps.

## Root-cause definition

A root-cause gap is a skill marked `gap` whose direct prerequisites are all
`mastered` (a skill with no prerequisites qualifies if it is failed). The
profile may include multiple root causes. A failed high-level skill with an
unmastered prerequisite is not yet a root cause; probing should determine
whether the weakness is lower in the graph. The teacher-facing explanation
should be short, evidence-based, and have a fixed fallback if optional LLM
generation is unavailable.

## Recovery plan construction

1. Select the target skill.
2. Collect its prerequisite closure, including the target.
3. Keep skills not yet mastered; unknown may be included only if the teacher
   chooses to assess/practice it.
4. Order the remaining skills topologically so every prerequisite appears
   before its dependent skill. Use the skill-file order to break ties.
5. Attach a small practice set to the first step only. Every generated answer
   is computed by Python code, never by an LLM, and stays server-side.

## Worked example: the four placeholder skills

The placeholder DAG is `addition → subtraction → division` and
`addition → multiplication → division`; division requires both subtraction
and multiplication.

Suppose the first target is division:

1. **Division wrong:** division becomes `gap`; addition, subtraction, and
   multiplication remain unknown. Division is not yet a root cause because its
   prerequisites are not all mastered.
2. **Subtraction correct:** subtraction and its prerequisite addition become
   `mastered`. Probe multiplication, the remaining unknown prerequisite.
3. **Multiplication wrong:** multiplication becomes `gap`; addition remains
   mastered. Multiplication is now a root-cause gap because its only
   prerequisite (addition) is mastered.
4. **Division is not retested:** its cause is below division; report
   multiplication as a root cause, plus division as a downstream gap if the
   profile retains directly failed skills.
5. The plan to return to division is multiplication first, then division;
   subtraction and addition are omitted because they are already mastered.

This example describes desired behavior, not executable backend logic.
