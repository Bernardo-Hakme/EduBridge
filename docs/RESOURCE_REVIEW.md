# Resource review (2026-11-28)

The practice resources in `backend/data/resources.json` were reviewed for
every active skill. Each page was opened in a rendering browser, and its
title, content, language version and licence were read. This was an AI
review (`checked_by: claude-browser-review`).

**Sign-off (2026-11-28):** André Amaral Thiele opened the 85 links in
[`RESOURCE_CHECKLIST.md`](RESOURCE_CHECKLIST.md), the first pick per skill,
audience and language, and confirmed they are good and working. Those 85 are
`verified: true` and are served to the app. The other 46 entries are
alternatives and stay `verified: false` until someone signs them off.

## Result in numbers

| | Before | After |
|---|---|---|
| Entries | 46 candidates + 3 TODOs | 131 candidates, 0 TODOs |
| Skills with a German learner link | 15 of 23 | 23 of 23 |
| Skills with an English learner link | 11 of 23 | 21 of 23 (not F05, P01) |
| Skills with a Ukrainian learner link | 1 of 23 | 23 of 23 |
| Skills with a tutor lesson | 10 of 23 | 18 of 23 |
| Links to a topic hub or whole unit instead of a specific page | 30 (19 Serlo hubs, 11 IM units) | 0 |

## Providers

| Provider | Used for | Licence (as stated on the site) | Notes |
|---|---|---|---|
| Serlo (`de.serlo.org`) | German learners: exercise sets with worked solutions, short articles | CC BY-SA 4.0 | Aimed at Klasse 5 and up, so nothing for counting (N01) or place value to 100 (N02). Embedded YouTube and GeoGebra load only after a consent click. |
| PhET (`phet.colorado.edu`) | Interactive simulations in en, de and, where translated, uk | CC BY-NC 4.0 | Links open the simulation itself in the learner's language (`<sim>_de.html`). No Ukrainian build exists for Number Play, Ratio and Proportion or Unit Rates. |
| Khan Academy (`uk.` and `www.khanacademy.org`) | Ukrainian learners (main source) and English learners where PhET has nothing | Terms of Service, not an open licence | Only linked, never copied. Exercises work without an account; progress is not saved. |
| Illustrative Mathematics (`accessim.org`) | Tutors: one specific lesson plan per skill | CC BY-NC 4.0 | US curriculum and US grade levels. Lesson pages are open; practice-problem solutions need an IM sign-in. |

The PhET and IM licences are non-commercial. That fits EduBridge as a
charity project. Linking does not need a licence at all; the licence only
matters if content is ever copied or embedded.

## What changed in the old list

- **Wrong content fixed.** F06 (decimal notation) and F07 (decimal
  operations) pointed at IM Grade 5 Unit 6, which covers fraction addition,
  place-value patterns and comparing products, not decimals. They now point
  at Grade 4 Unit 4 "Compare and Order Decimals" and Grade 5 Unit 5 "Analyze
  Addition Mistakes". Lesson 13 there targets exactly the right-aligned
  digit mistake (0.6 + 0.25 = 0.31).
- **Too narrow fixed.** F04 (unlike denominators) pointed at IM Grade 4
  Unit 3, which only covers like denominators. It now points at Grade 5
  Unit 6 "All Sorts of Denominators".
- **Too advanced replaced.** F08 pointed at Serlo "Prozentrechnung mittels
  Formeln" (formulas for base, rate and percentage). It now starts with the
  exercise set "how much is 30 % of …" and the article "Prozent".
- **Hubs replaced by pages.** Every Serlo topic hub (for example "Addition –
  Grundlagen & Übungen") is replaced by the exercise set and the article
  inside it that match the skill.
- **Dropped.** PhET "Number Compare" (compares quantities up to 10; we do
  not test that) and the duplicate IM unit links.
- **TODOs filled.** N02 (PhET Make a Ten, whose learning goals name tens
  and ones; IM Grade 1 "Numbers with Tens and Ones"); N07 (Serlo rounding
  exercises; IM Grade 4 "Round Numbers"); P01 (Serlo word problems; IM
  Grade 2 "Story Problems and Diagrams").

## Best pick per skill

This is the first entry served per language. Full list and notes are in
`resources.json`.

| Skill | de (learner) | en (learner) | uk (learner) | Tutor (en) |
|---|---|---|---|---|
| N01 Counting to 20 | PhET Zahlenspiel | PhET Number Play | Khan: Лічба | – |
| N02 Place value to 100 | PhET Mach zehn draus | PhET Make a Ten | PhET Влуч в десятку! | IM G1 Numbers with Tens and Ones |
| N03 Add/subtract within 20 | Serlo Aufgaben zur Addition | PhET Make a Ten | PhET Влуч в десятку! | – |
| N04 Within 100, regrouping | Serlo Aufgaben zur Subtraktion | Khan: Add/sub within 100 | Khan: в межах 100 | IM G2 Subtract 2 Digits |
| N05 Times tables | Serlo Aufgaben zum Einmaleins | PhET Arithmetic | PhET Арифметика | IM G3 Multiplication for Equal Groups |
| N06 Division concept | Serlo Aufgaben zur Division | PhET Arithmetic | PhET Арифметика | IM G3 How Many Groups? |
| N07 Large numbers, rounding | Serlo Aufgaben zum Runden | Khan: Place value to 1,000,000* | Khan: розряди до 1 000 000* | IM G4 Round Numbers |
| N08 Column addition | Serlo schriftliche Addition (Aufgaben) | Khan: Add/sub to 1,000,000 | Khan: same in uk | IM G4 Standard Algorithm |
| N09 Long multiplication | Serlo schriftliches Multiplizieren (starts with 17·13) | PhET Area Model Multiplication | PhET same in uk | – |
| N10 Long division | Serlo Schriftliche Division | Khan: Multi-digit multiply/divide | Khan: same in uk | – |
| N14 Factors, LCM | Serlo Aufgaben zu ggT und kgV | Khan: Factors and multiples | Khan: Дільники та кратні | IM G4 Find Factors and Multiples |
| F01 Unit fractions | Serlo Bruchteile veranschaulichen | PhET Fractions: Intro | PhET Дроби: Вступ | IM G3 Name Parts as Fractions |
| F02 Number line, equivalence | Serlo Erweitern von Brüchen | PhET Fractions: Equality | PhET Дроби: Рівність | IM G3 Equivalent Fractions on a Number Line |
| F03 Compare fractions | Serlo Ordnen von Brüchen | PhET Fraction Matcher | PhET Порівняння дробів | IM G4 Use Common Denominators to Compare |
| F04 Add/subtract fractions | Serlo Addition/Subtraktion von Brüchen | Khan: different denominators | Khan: same in uk | IM G5 All Sorts of Denominators |
| F05 Multiply/divide fractions | Serlo Multiplikation von Brüchen | – (falls back to nothing) | Khan: Множення дробів | IM G5 Multiply Fractions; G6 Dividing by Fractions |
| F06 Decimal notation | Serlo Vergleich von Dezimalbrüchen | Khan: Decimals and place value | Khan: Десяткові дроби | IM G4 Compare and Order Decimals |
| F07 Decimal addition | Serlo Addition von Dezimalbrüchen | Khan: Add and subtract decimals | Khan: same in uk | IM G5 Analyze Addition Mistakes |
| F08 Percent of an amount | Serlo Prozentwert berechnen | Khan: Percentages | Khan: Відсотки | IM G6 Finding This Percent of That |
| R01 Ratio tables | Serlo direkte Proportionalität | PhET Ratio and Proportion | Khan: Співвідношення | IM G6 Representing Ratios with Tables |
| R02 Unit rate, rule of three | Serlo Aufgaben zum Dreisatz | PhET Unit Rates | PhET Гра в пропорції | IM G6 How Much for One? |
| A01 '=' as equivalence | PhET Gleichheit schaffen | PhET Equality Explorer: Basics | PhET Дослідник рівностей | – |
| P01 Word problems | Serlo Textaufgaben | – | Khan: додавання та віднімання | IM G2 Story Problems and Diagrams |

\* Khan's place-value unit covers place value and expanded form; no rounding
section was seen. The Serlo and IM links do cover rounding.

## Known gaps and caveats

- **English learners:** no learner link for F05 and P01. The planner falls
  back to English only when the session language has nothing, so en
  sessions show nothing for those two.
- **No tutor lesson:** N01, N03, N09, N10, A01.
- **Level:** Serlo and IM Grade 6 pages are written for 10 to 12 year olds.
  For band-1 skills (N01 to N05, A01, P01) Serlo is the closest German
  option, not a perfect one. The A01 Serlo article and the Khan uk A01 link
  use variables (x + 3 = 5) and are flagged in `notes` as for older
  learners.
- **Consent:** some Serlo pages embed YouTube or GeoGebra, which load only
  after the learner clicks. The text and exercises work without it.
- **Regions:** all entries are `regions: null`. None of these pages is tied
  to one country's curriculum, money or units.
- **Link rot:** Khan Academy topic paths contain course IDs
  (`x18ca194a:`). Re-check them before each release.

## How to sign off

A person opens each link they want to show, checks that it fits the skill,
level and language, then sets in `resources.json`:

```json
"verified": true,
"checked_by": "<their name or initials>",
"last_checked": "<date>"
```

A spot-check is enough to start: the first entry per skill and language
(the table above) is what learners see first. After editing, run
`python -m pytest tests/test_content.py`. The tests check that every verified
entry names a person in `checked_by` (not `automated-fetch` or
`claude-browser-review`) and that every active skill has at least one
verified learner resource.
