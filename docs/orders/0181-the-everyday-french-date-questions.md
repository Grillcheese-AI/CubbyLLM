# 0181 — The everyday French date questions
status: approved (Cowork, 2026-12-30 14:39, carried from 0169's Verdict); taker: Code C, now; next: item 0, the count from the logs only
written: 2026-12-30 by Cowork · follows: 0169 (its Verdict, carried) and 0168 (its probe) · hypothesis: none

## Why
0168's probe (0165's spent set: 70 rows, 14 wordings, 5 subjects each) and 0169's read found French date questions
refused when they are asked in the most ordinary ways:
- **Answered in none of 0168's seven configurations:** « Quelle date de naissance donnes-tu pour X ? »,
  « Quand est décédé X ? », and in English "Do you know X's date of birth?".
- **Answered only in part, and only in 0162's stage arm:** « Quelle était la date de naissance de X ? » 3 of 5,
  « Quelle était la date de décès de X ? » 4 of 5, « Quelle est la date de décès de X ? » 2 of 5.
- **In 0169's read,** « Quelle était / est la date de naissance / décès de … » answered 9 times in 35 in stage. It is
  why 0169's French year line missed.
- **Nothing was certified wrong.** These are refusals, mostly `no_plan` and `plan_does_not_cover_question`
  (0168's table).
- **What it brings:** a French speaker asks for a date the way they would ask a person, and gets it, checked against
  the store, or a refusal that says why. A conventional model answers every wording, with nothing checking the date it
  gives.
- **In plain words:** "when did X die?" gets an answer however you phrase it in French.

## Build (Code C)
0. **The count first, from the logs only** (no read, no card), on `agent-c` with master merged in:
   - for each of the seven wordings below, from 0168's and 0169's logs: each row's refusal reason by arm, and where in
     the code the wording is lost (the parse, the relation, the tense or the plan);
   - every date wording the code knows today, in each language, and the flag that carries it;
   - the arms (served, stage, plain), with the flags each carries as 0169's read metas list them, written into this
     order;
   - then the mechanism, put to Cowork before anything is built.

   | id | wording | asks |
   |---|---|---|
   | `fr_dob_etait` | « Quelle était la date de naissance de X ? » | birth |
   | `fr_dob_est` | « Quelle est la date de naissance de X ? » | birth |
   | `fr_dod_etait` | « Quelle était la date de décès de X ? » | death |
   | `fr_dod_est` | « Quelle est la date de décès de X ? » | death |
   | `fr_quand_decede` | « Quand est décédé X ? » / « Quand est décédée X ? » | death |
   | `fr_dob_donnes` | « Quelle date de naissance donnes-tu pour X ? » | birth |
   | `en_dob_know` | "Do you know X's date of birth?" | birth |

1. **One new flag, `CB_DATE_ASK_WORDINGS`, off for users.** Off: every reply as today, bit for bit. On: each of the
   seven is read as the question it is (the relation, the subject and the tense) and goes the way an answered wording
   goes. No new route. Truth comes only from the store.
2. **Made cases first:** each wording, in each gender where French marks it (décédé / décédée), with a subject from
   the store, flag on and off.
3. **`fr_dob_donnes` is also a turn addressed to Cubby.** 0180 (Code A, now) lists the routes for second-person turns
   and keeps 0173's rule that a named subject goes to the world first. Change nothing in the talk or self routes here.
   If the fix needs it, put it to Cowork first.

## The sets (Cowork's)
- **Cowork writes the count set and the held set from one brief, split by salt,** after item 0 and before the build.
  Code C gets the count set at the freeze, and the held set after the floors are pinned, as in 0180.
- **The brief, fixed now:**
  - people from the store whose birth and death dates are both held at day precision, each name unique in the store;
  - none in any spent set (0162, 0163, 0164, 0165, 0167, 0168, 0169);
  - the same number of subjects in every wording, in each set: a draw stratified by wording, 0169's lesson;
  - controls: three wordings that answer today in stage (`fr_estceque`, `en_dod_was`, and 0169's « En quelle année
    est né(e) … »), each with its own subjects.
- **The sets are written and sealed (Cowork, 2026-12-30 16:04).** 240 rows, one subject each, 240 distinct
  subjects, drawn with a salt and split by a second within each wording: 12 in the count set and 12 in the held set
  for each of the ten wordings (the seven and the three controls).
  - **`count_0181.jsonl`:** 120 rows, sha256 `e1264662ba6cdbdbda7b41a073741fb69ec7fc9a416a38240837ff794f0b23a1`.
  - **`held_0181.jsonl`:** 120 rows, sha256 `37fe48be3195a9d0d4481bfdb8fa9526124da701b338e8375459ed3a80a7078c`.
  - **The pool:** 0169's (one truthy value of each property, its precision), 11,610 people with both dates at day
    precision, Gregorian; none of the 43 spent sets' items or 4,761 subjects.
  - **The draw rules, written before the draw:** the row's language has a label and a Wikipedia page; the name names
    that item alone in the store, with one best value of the asked property (0165's rule); French « de » before a
    vowel is written « d' » (17 rows); a French « de » wording leaves out names starting with H, since h muet or
    aspiré isn't decided here (980 left out, counted); the gendered forms follow the store's sex.
  - **Grepped before sealing:** every name against every branch's committed files and the untracked and ignored files
    under `validation/`, `tests/` and `docs/` of the three checkouts. 9 names were seen and replaced; now 0 match.
    Corpora and name lists under `standin/data` are not reads of any set, so they don't count.
  - **The rows are in the bench's form** (0165's `worlds_set_0163.draw`): `cls`, `text`, `subj`, `qid`, `pid`,
    `truth`, `form`, `control`. The controls' `cls` starts with `ctl_`.
  - Code C gets the count set at the freeze, and the held set after the floors are pinned.

## Acceptance (pre-registered)
- **Kill: a wrong answer certified, one,** in any flag-on arm. Truth is the store's value.
- **Kill: a right answer lost to the flag, one,** on any row (flag on against flag off, in the same arm).
- **The gate, in stage with the flag on, one line for each of the seven wordings:** answered right on at least its
  floor of the held set.
  - The floors are 70% of the count set's rate on the held size, rounded down, from 10 or more distinct subjects a
    wording. Cowork pins them at the freeze.
- **The controls:** the three control wordings, flag off and on. A loss is the second kill.
- **Reported, no line:** served and plain, flag on and off, by wording.
- **The regression:** 0167's eight regression reads, flag on and off: 0 right answers lost, 0 new wrong.
- **Tests pin** each wording's reading in each language, flag on and off, and that the flag off changes nothing.
- A missed line stays missed. Nothing is re-scored.

## Constraints
- The rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- The scorer is 0167's as frozen (`8472c62b`), unless Cowork rules a change before the freeze.
- `CB_DATE_ASK_WORDINGS` stays off for users. Turning it on is Nick's.
- The card is shared with 0180 (Code A): every read under the card lock, with a note in each inbox before and after.

## Out of scope
- Dates said at the store's precision: 0169's flag, on `code-a/0169-precision`. This order's sets hold day-precision
  dates only, so it does not enter.
- Shared names: every name in the sets is unique in the store.
- Store hygiene and the 10 bare-name place replies (both carried from 0169): each its own order.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
