# Content authoring guide

All diagnostic content lives in `backend/data/` and is validated at startup.
The original hand-drafted seed is archived at
`backend/data/seed/edubridge_math_seed.json`; the files below were split from
it and are now the source of truth.

After editing `skills.json`, `items.json` or `misconceptions.json`, run
`python -m app.content.stamp` (add `--bump minor` for meaningful changes). The
`content_version` is a semver plus a hash of these files; the backend refuses
to start if the hash is stale. Each session stores the version it used.

## Years and bands

Year 1 is about age 6-7 (German Klasse 1, US grade 1, Dutch groep 3). Bands
group two school years:

| Band | Years | Ages | Tier |
|---|---|---|---|
| 1 | 1-2 | 6-8 | MVP |
| 2 | 3-4 | 8-10 | MVP |
| 3 | 5-6 | 10-12 | MVP |
| 4 | 7-8 | 12-14 | stretch |
| 5 | 9-10 | 14-16 | stretch |

A student has an **age band**; the diagnostic starts one band lower and only
tests skills up to the age band (see `docs/ADAPTIVE_ENGINE.md`). Never place a
child by age.

## Skills (`skills.json`)

```json
{
  "id": "F04",
  "name_i18n": {"en": "Add/subtract fractions (like and unlike denominators)", "de": "...", "uk": "..."},
  "strand": "fractions",
  "nl_domain": "Getallen",
  "year_intro": 5,
  "prereqs": ["F02", "N14"],
  "keystone": true,
  "band": 3,
  "tier": "mvp",
  "active": true,
  "i18n_review": {"de": "machine", "uk": "machine"}
}
```

- 53 skills, 23 active (the MVP slice: N01-N10, N14, F01-F08, R01, R02, A01,
  P01). Inactive skills stay in the file and are not served.
- `keystone: true` marks skills that need two items and whose mastery implies
  their prerequisites.

Validation rules: unique IDs; prerequisites exist; the graph is acyclic; no
prerequisite has a later `year_intro`; the active set is closed under
prerequisites; active skills have `en` and `de` names.

## Items (`items.json`)

```json
{
  "id": "Q-F04",
  "skill": "F04",
  "type": "mc",
  "stem_i18n": {"en": "1/2 + 1/3 = ?", "de": "1/2 + 1/3 = ?", "uk": "1/2 + 1/3 = ?"},
  "options": [
    {"id": "Q-F04-o0", "text_i18n": {"en": "2/6", "...": "..."}, "misconception": "ADD_NUM_MULT_DEN"},
    {"id": "Q-F04-o1", "text_i18n": {"en": "5/6", "...": "..."}, "misconception": null},
    {"id": "Q-F04-o2", "text_i18n": {"en": "2/5", "...": "..."}, "misconception": "ADD_NUM_ADD_DEN"}
  ],
  "correct_option_id": "Q-F04-o1",
  "difficulty": 3,
  "anchor": true,
  "band": 3,
  "language_load": "none",
  "needs_translation": false,
  "i18n_review": {"de": "machine", "uk": "machine"}
}
```

- Option IDs are `<item id>-o<k>` and stable. The seed listed the correct
  option first everywhere; the split permuted each item's options once
  (seeded by item ID) so the key is not always `-o0`. The server shuffles
  again per session when serving.
- `type` is `mc` or `numeric`. For a numeric item the options are the
  anticipated answers: a typed value matching a distractor records its
  misconception. No current item is numeric.
- Optional: `fluency` (fact recall; **never timed**: do not write time limits
  into stems), `visual` (a picture the client must draw), `pair` (the
  verbal/non-verbal twin).

Validation rules: every misconception ID exists; the correct option has no
misconception; option texts are distinct per language; every active skill has
an item; every active keystone has at least two distinct items (static plus
generator output); pairs point at each other and test the same skill; active
items have `en` and `de` texts.

## Misconception tagging (`misconceptions.json`)

Each wrong option names the error that produces it, for example
`ADD_NUM_ADD_DEN` (1/2 + 1/3 = 2/5) or `SMALLER_FROM_LARGER` (62 - 38 = 36).
Tag a distractor only when the error reliably produces that value; leave
`misconception: null` for near misses with no clear cause.

Each misconception that active content can reveal also has after-test
explanations (the loader requires them in `en` and `de`):

- `learner_i18n`: a short, friendly "common trap and how to avoid it" note,
  shown on the learner's next-steps page. Use its **own example**, never the
  numbers of a test question (a later diagnostic could show the same item),
  and no blame, scores or codes.
- `tutor_i18n`: why learners make this error and one concrete teaching move.
- `i18n_review` per language, English included: `machine` until a maths
  teacher has reviewed the text, then `reviewed`. `drafted_by` records the
  origin.

The current 28 sets of texts (en/de/uk) were drafted by an AI (Claude) on
2026-11-28 and are all unreviewed. `description` stays the short technical
label (English).

## Language load and translation

- `language_load`: `none` (symbols only), `low` (short instruction), `high`
  (word problem). The engine serves the most language-light unserved item
  first.
- Keep **verbal/non-verbal pairs** (`Q-P01v` / `Q-P01n`): if the number
  version is right and the word version wrong, the result shows a language
  flag instead of a maths gap.
- Texts are stored per language in `stem_i18n` / `text_i18n` / `name_i18n`.
  `en` is the source; `de` is required for active content; `uk` is optional.
- Notation follows the language: `×` and `÷` in English, `·` and `:` in German
  and Ukrainian; decimal comma in `de`/`uk`; no thousands separators in
  `de`/`uk` numbers below 10 000.
- Every non-English text has `i18n_review`: `machine` until a native-speaking
  maths teacher has checked it, then `reviewed`. The API passes this on and the
  UI must label machine translations. All current `de` and `uk` texts are
  machine translations.
- Arabic is not offered yet: it needs right-to-left layout and a decision on
  Western versus Eastern Arabic digits in the UI.

## Question generators

Generators live in `backend/app/content/generators/` and register per skill:

```python
@register_generator("F04", difficulty=3, band=3, language_load="none")
def add_unlike_fractions(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    ...
    return {
        "skill_id": "F04",
        "stem": {"en": "1/2 + 1/3 = ?", "de": "...", "uk": "..."},
        "correct": Fraction(1, 2) + Fraction(1, 3),
        "distractors": [
            (add_num_add_den(left, right), "ADD_NUM_ADD_DEN"),
            (add_num_mult_den(left, right), "ADD_NUM_MULT_DEN"),
        ],
        "value_style": "fraction",
    }
```

Rules:

- Compute the correct answer with integers or `fractions.Fraction`; never
  hard-code it and never ask an LLM.
- Every distractor comes from a **named buggy procedure** (a function whose
  docstring names the misconception ID it models).
- Reject parameter draws where options coincide or a buggy pick is ambiguous.
- Items are `G-<skill>-<seed>`; the same seed gives the same item, and only the
  seed is stored with the answer.
- Generators exist for every active skill except F05 and P01 (they use static
  items). Tests recompute every answer independently from the stem.

## Resources (`resources.json`)

Fields: `skill_id`, `title`, `url`, `provider`, `language`, `format`
(`interactive`, `article+exercises`, `lessons`, ...), `audience` (`learner` or
`tutor`; missing = `learner`), `regions` (ISO 3166-1 alpha-2 countries the
resource is made for, e.g. `["DE"]`; `null` = usable anywhere), `curriculum`
(optional, e.g. `DE-BY-LehrplanPLUS`), `level`, `license`, `verified`,
`last_checked`, `checked_by`, `notes`, `todo`. One entry per skill; repeat a
page for each skill it covers.

How a resource is chosen (`planner.resources_for`):

1. Language: resources in the requested language; English only if there are
   none. Learner resources use the session language, tutor resources the
   tutor's requested language.
2. Region: the cohort's country (`Cohort.region`, overridable with
   `?region=`). Resources made for that country come first, then universal
   ones; resources tagged only for other countries are left out.
3. Unverified entries are never served.

Tag `regions` only when a page is really country-specific (curriculum, money,
units, school terms). The current candidates are all `null`: PhET and
Illustrative Mathematics are not tied to a country, and Serlo's maths pages
work in any German-speaking country.

- Only `verified: true` entries are served (by language, English fallback).
  Setting it is a human step: open the page, check content, level, language
  and licence, then fill `license`, `last_checked` (date) and `checked_by`.
- Unverified **candidates** have a URL and `notes` saying what is still
  unchecked. Unverified **TODOs** have `url: null` and a `todo`.
- All URLs must be `https`. Curation metadata (`notes`, `checked_by`, ...) is
  never sent to clients.
- Never add a URL nobody has opened. The current 131 candidates (Serlo, PhET,
  Khan Academy, Illustrative Mathematics via AccessIM) were opened in a
  rendering browser on 2026-11-28 by an AI review (`checked_by:
  claude-browser-review`); each entry's `notes` say what was seen. On the same
  day a person signed off the first entry per skill, audience and language
  (85 entries, `verified: true`); the rest are unverified alternatives. The
  review and the sign-off steps are in
  [`RESOURCE_REVIEW.md`](RESOURCE_REVIEW.md).
- Link to the most specific page: an exercise set or article, a PhET build in
  the right language (`..._de.html`), a single IM lesson. Not a topic hub.
- Order matters: within one language and region, entries are served in file
  order, so put the best pick for a skill first.
