# Three-minute demo script

> Every number in this demo comes from **simulation** on synthetic learners
> (`python -m app.sim`) or from the fictional `DEMO` cohort, whose answers are
> also simulated. There are no results with children. Say so out loud and keep
> the "simulated" labels visible.

## 0:00-0:35: The need

**TODO: Presenter A**: Describe the situation of a child whose schooling was
interrupted and who struggles with a classroom-level maths topic, without
presenting a fictional child as a real case. The tutor does not know which
earlier skill is missing; a score would not tell them.

## 0:35-1:05: The impact

Explain the tutor-centred approach: EduBridge finds the likely root-cause gap
and an order for practice, so the tutor's limited time goes to the right skill.
It diagnoses by skill, not by age, and separates language from maths (word
problems have a number-only twin; content is stored per language). Connect to
the Charity Challenge and the partner organizations' work. **TODO:** add a
reach/depth hypothesis only if a partner or user feedback supports it; do not
invent figures.

## 1:05-2:20: Live demo

Prepare: `python -m app.seed`, backend and frontend running.

1. Home page: the skill graph (23 MVP skills) is loaded from `/api/skills`.
2. **Try diagnostic**: enter an alias such as `Lion-7` (never a real name).
   Answer a few questions. Point out that the page never says right or wrong,
   that options are sent as IDs, and that German/Ukrainian texts are labelled
   as machine translations.
3. Finish and open the result: root cause, recovery order with reasons
   ("blocked by ..."), the misconceptions behind wrong answers, and the
   explanation (template, works offline).
4. **Teacher view**: the `DEMO` cohort heatmap. Say clearly: fictional
   learners, simulated answers, real engine output.
5. Optionally show `docs/ADAPTIVE_ENGINE.md` -> Simulation: engine behaviour on
   500 synthetic learners. Quote it as "simulated": mean 17.44 questions,
   root-cause precision 0.279 and recall 0.483 with a 1/3 guess rate; 1.000 and
   0.984 without guessing or slips. The honest message is that guessing on
   one-item checks is the main weakness to fix next.

## 2:20-3:00: Close

Summarize: a short adaptive check that points a tutor at the root-cause skill
and the practice order, built to keep language and maths apart. Known
limitations: no validation with children yet, content and translations need
teacher and native-speaker review, practice resources still to be curated.
**TODO:** next step agreed with a charity partner.

## Demo readiness checklist

- [ ] `/api/health`, `/api/skills` and `/docs` respond.
- [ ] `python -m app.seed` has been run; the teacher view shows 12 simulated rows.
- [ ] Runs without an LLM key and without internet after setup.
- [ ] Only fictional aliases in the demo.
- [ ] Backup recording and screenshots in case the live demo fails.
- [ ] Every number on a slide is labelled "simulated, not results with children".
