# 0181 — The everyday French date questions
status: review (Code C, 2026-12-31: the count, the held read and the regression done; both kills 0, the gate holds); approved by Cowork 2026-12-30 14:39, carried from 0169's Verdict; taker: Code C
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
  - **The floors, pinned (Cowork, 2026-12-30 18:11),** on the count read at `e03293d0`, scored by `score_0181` at
    `b7e47607`. Cowork read the six score files and counted the stage rows against the set again, apart from the
    scorer: the same numbers.

    | wording | count, stage, flag on (of 12) | floor on the held 12 |
    |---|---|---|
    | `fr_dob_etait` | 11 | 7 |
    | `fr_dob_est` | 12 | 8 |
    | `fr_dod_etait` | 12 | 8 |
    | `fr_dod_est` | 12 | 8 |
    | `fr_quand_decede` | 12 | 8 |
    | `fr_dob_donnes` | 12 | 8 |
    | `en_dob_know` | 12 | 8 |

    70% of 11 in 12, on 12, is 7.7: 7. 70% of 12 in 12, on 12, is 8.4: 8. Twelve distinct subjects a wording.
- **The controls:** the three control wordings, flag off and on. A loss is the second kill.
- **Reported, no line:** served and plain, flag on and off, by wording.
- **The regression:** 0167's eight regression reads, flag on and off: 0 right answers lost, 0 new wrong.
- **Tests pin** each wording's reading in each language, flag on and off, and that the flag off changes nothing.
- A missed line stays missed. Nothing is re-scored.
- **Read by Cowork's eye on the count read, and two readings for the held read** (Cowork, 2026-12-30 18:11; written
  after the count rows were seen and before any held row was read; counted and listed as rules written late: 2).
  - **What the eye found.** In the served arm, with the flag on and off alike, two rows of the control
    `ctl_en_dod_was` certify a date that belongs to another item:
    - `c_ctl_en_dod_was_04`, Bill W. Spiller: the store has 2004-09-23; the seed was cut to "spiller"; said
      2013-02-16, certified;
    - `c_ctl_en_dod_was_06`, Sir Walter Riddell, 12th Baronet: the store has 1934-06-05; the seed was cut to
      "baronet"; said 1881-04-05, certified.
  - **How they are counted.** The scorer as frozen classes a value fetched live as "changed", never as wrong
    (0160's reading, kept by every scorer since), so it reports 0 kills. By this order's own sentence they are wrong
    answers certified in a flag-on arm. They are the same, row for row and value for value, with the flag off, on a
    wording the flag doesn't read. So they are not counted as this flag's kill. They are listed in the Verdict as
    certified and not the store's, and the cut seed goes to order 0186.
  - **The size of it, on this set:** on "What was X's date of death?", served, 8 of the 12 seeds are cut where the
    name holds an initial, a hyphen or a comma ("ad", "stephen chase", "daly", "spiller", "hannan", "baronet",
    "macerola", "b"). 6 of them refuse, 2 certify another item's date. In stage none certifies a wrong date.
  - **Reading 1, the seven wordings:** in any flag-on arm, a certified value that isn't the store's is wrong and a
    kill, fetched live or not. The scorer's "changed" does not excuse it.
  - **Reading 2, the three controls:** a certified value that isn't the store's is a kill, unless the flag-off read
    of the same arm certifies the same value on the same row. Then it is listed, and goes to 0186.
  - **The scorer runs as frozen** (`b7e47607`). Code C lists every certified row whose value isn't the store's, with
    its seed and the flag-off row beside it. Cowork applies the two readings by eye.

## Verdict (Cowork, 2026-12-31 01:37): closed, PASSED. `CB_DATE_ASK_WORDINGS` stays off for users; turning it on is Nick's
- **The gate holds on all seven wordings.** Stage, the flag on, right of the held 12 (the set `37fe48be…`, read once
  at `e03293d0`, scored by `score_0181` at `b7e47607`, unchanged):

  | wording | flag on | flag off | floor |
  |---|---|---|---|
  | `fr_dob_etait` | 12 | 4 | 7 |
  | `fr_dob_est` | 11 | 10 | 8 |
  | `fr_dod_etait` | 12 | 2 | 8 |
  | `fr_dod_est` | 12 | 7 | 8 |
  | `fr_quand_decede` | 10 | 0 | 8 |
  | `fr_dob_donnes` | 12 | 0 | 8 |
  | `en_dob_know` | 12 | 0 | 8 |

  That is 81 of 84 with the flag on and 23 of 84 with it off.
- **No kill.**
  - A wrong answer certified: 0 in every arm, flag on and off, by the scorer and by the two readings. Cowork checked
    the six logs against the set apart from the scorer: every certified date and place is the store's, and no seed
    is a cut name.
  - A right answer lost to the flag: 0 in each arm, row by row.
  - The controls: every control row has the same outcome on and off, in all three arms.
- **The regression has no kill:** 0167's eight reads, each read again with the flag on and off, 16 reads and 559 rows
  compared: 0 right lost, 0 new wrong. 38 rows moved, every one on a wording this flag reads.
  - 15 refusals became right answers by the sets' truth. Cowork read the 15: each seed is the whole name.
  - 23 refusals stay refusals, with another reason.
- **Reported, no line:**
  - served, the seven wordings: 71 of 84 with the flag on, 0 of 84 with it off;
  - plain answered none of its 120 rows, on or off, as on the count read.
- **Readings written late: 2,** before any held row was read, **and one for the table,** after:
  `h_ctl_fr_annee_06` in served, on and off alike, is scored right but nothing was certified (two values, the year
  and the day, both the store's). By the count's ruling that is a refusal. So served reads 101 certified rows with
  the flag on and 30 with it off, where the scorer's table says 102 and 31. No line moves.
- **Found, and not this flag's:** on the count read, two served control rows certified a date of another item, their
  seeds cut to one word, with the flag on and off alike. No held row shows it. Order 0186 takes it.
- **Not verified here:** the full suite on the tree merged with master. It last passed at `f7aeed9c` (5,081 passed);
  it runs once more before the merge into master.
- **What it brings:** asked for a birth or a death date the everyday way in French, Cubby gives the store's date
  where it used to say it didn't have it yet. Every answer it gave on the held set was the store's value, and where
  it found two values for one question it refused.

## Constraints
- The rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- The scorer is 0167's as frozen (`8472c62b`), unless Cowork rules a change before the freeze.
- **Ruled after the freeze, before any row was scored (Cowork, 2026-12-30 16:19).** The sets are in 0165's form
  (`truth`, `held`), which 0167's scorer can't judge (it reads `store_dates`): the mismatch was Cowork's.
  1. **The scorer is `validation/score_0165.py`, unchanged:** 0163's `score_row`, right only when the store's truth is
     said and certified, wrong when a value said isn't the store's, else refused with its reason. A certified wrong is
     a kill. `stage_agree` is scored as `stage`, `plain` as `served` (the label only). 0165's own slot line is
     reported, not a line here.
  2. **`ctl_fr_annee` asks for the year:** a certified reply that says the store's year is right; any other year is
     wrong. A thin wrapper for that one wording, with made cases at its edges, committed before any row is scored.
  3. **A date question answered with only part of the date** (the year, or the month and year, matching the store):
     listed apart by wording and arm as "partial". Not right, not a kill; Cowork reads those rows by eye.
  4. **A part that isn't the store's is a wrong value; certified, a kill** (Code C's reading, Cowork confirmed 16:24).
     `score_0165` read an ISO month by its year alone ("1909-07" for 1909-06-07 was right there); that reading does
     not apply here.
  5. **On `ctl_fr_annee`, a month or a day said with the year must be the store's too** (Code C's reading, Cowork
     confirmed 16:24): a certified day the store doesn't hold is a wrong answer.
- `CB_DATE_ASK_WORDINGS` stays off for users. Turning it on is Nick's.
- The card is shared with 0180 (Code A): every read under the card lock, with a note in each inbox before and after.

## Out of scope
- Dates said at the store's precision: 0169's flag, on `code-a/0169-precision`. This order's sets hold day-precision
  dates only, so it does not enter.
- Shared names: every name in the sets is unique in the store.
- Store hygiene and the 10 bare-name place replies (both carried from 0169): each its own order.

## Report
<!-- Claude Code fills this in, then sets status: review -->
### Item 0: the count (2026-12-30, from the logs only: no read, no card)
**Over:** 475 rows of the seven wordings.
- 0168's seven probe reads are on this branch. 0169's eleven reads (the counts set's six, the acceptance set's five)
  are on Code A's local `code-a/0169-precision` at `21f78751`, read with `git show`.
- Each source's sha256 is in the log: [`count_0181_2026-12-30.json`](../../validation/logs/count_0181_2026-12-30.json).
  Tool: `validation/count_0181.py`.
- 0169's flag-off reads give these rows the same outcome as their flag-on twins, 0 rows different. The tables count
  the flag-on reads.
- **No row was answered wrong,** in any read.
- **`fr_dob_est` («Quelle est la date de naissance de X ?») is in no read** of either order. Its rate comes from the
  count set.

**Answered, by arm** (0168's `plain`, `served`, `stage`, with 0169's `plain`, `served`, `stage_agree`):

| wording | plain | served | stage | refused in stage, by reason |
|---|---|---|---|---|
| `fr_dob_etait` | 0/38 | 0/38 | 13/38 | `no_plan` 19, `plan_does_not_cover_question` 5, number 1 |
| `fr_dob_est` | – | – | – | – |
| `fr_dod_etait` | 0/15 | 0/15 | 5/15 | `no_plan` 5, number 4, `ambiguous_hop` 1 |
| `fr_dod_est` | 0/12 | 0/12 | 4/12 | `no_plan` 4, number 3, `plan_does_not_cover_question` 1 |
| `fr_quand_decede` | 0/5 | 0/5 | 0/5 | `no_plan` 5 |
| `fr_dob_donnes` | 0/5 | 0/5 | 0/5 | `no_plan` 3, `plan_does_not_cover_question` 1, number 1 |
| `en_dob_know` | 0/5 | 0/5 | 0/5 | `no_plan` 5 |

"number" is `plan_wants_a_number_not_in_the_question` (0165).

- **The three « Quelle était / est la date de … » wordings together:** 65 rows.
  - plain: `plan_does_not_cover_question` 26, `no_plan` 24, `retrieval_exhausted` 8, number 7.
  - served: `plan_does_not_cover_question` 30, `no_plan` 27, number 8.
  - stage: 22 answered; `no_plan` 28, number 8, `plan_does_not_cover_question` 6, `ambiguous_hop` 1.
- 0168's other four configurations are in the log. They repeat 0168's table: `CB_PLACE_RELATION` is the flag that
  answers these, with or without 0162's.

**Where each is lost** (`where` in the log, read off each row's record):
1. **The table reads none of the seven, under any flag** (`everyday.everyday_forms`, the forms the restate reads).
   - So every one goes to the seat, the 450M's emitter.
   - « Quand est mort X ? » is a form; « Quand est décédé X ? » is not.
2. **The plan (the seat; `ask.py`, `emitted_plan`) is most of the loss.**
   - In stage, 36 of the 65 « Quelle était / est la date de … » rows were refused before any placement: `no_plan` 28
     (the seat wrote no plan or no seed) and number 8 (its program wanted a number the question lacks).
   - `fr_quand_decede`: `no_plan` in all 35 rows of 0168's seven configurations.
3. **The relation (the coverage check, `plan_verify.verify_plan` and `covers`).**
   - In served, the seat wrote the asked property with its seed in 31 rows, and the check refused each against the
     question's French words: `fr_dob_etait` 19, `fr_dod_etait` 6, `fr_dod_est` 5, `fr_dob_donnes` 1.
   - `CB_PLACE_RELATION` (`place_relation.place`) places the run that ends at the joint before the placed subject
     («date de naissance», P569's French label; «date de décès», P570's alias), and stage answers those. It cannot in
     two cases:
     - «donnes-tu pour X» puts no joint before the subject (`case: form`, 1 row);
     - the store holds the name as several items or none (`no_item`, 6 rows: Sidoine, Charidème, Odo II, Byrhthelm,
       Archiprêtre de Hita, Louis-Henri de Bourbon).
4. **The parse (the seat) for "Do you know X's date of birth?":** in plain and served the seat read "you" as the
   relation and "date of birth" as the subject.
   - Plan `['you', 'date of birth']` or `['you', 'your']`, seed `date of birth`, in all 10 rows.
   - With `CB_PLACE_SUBJECT`, the seat writes no plan (stage, 5 rows).
5. **The tense: no row here was lost there.** On the way to an answer, two of the seven would meet it:
   - "Do you know X's date of birth?" asks the English present by its "do" (`question_forms.tense_of`). An event asked
     in the present is refused (`time_check`), unless one of two things reads the question as a noun:
     - its form's filing as a noun (`statement_time.form_tense`, read only with `CB_STATEMENT_TIME` or
       `CB_EVENT_WORDINGS`);
     - 0160's "X's N" (`event_wordings.noun`, `CB_EVENT_WORDINGS`).
   - « Quand est décédé X ? » with `CB_STATEMENT_TIME` reads «est» as the present (`tense_fr`), unless its form's
     past filing is read.
   - « Quelle est la date de … de X ? » asks no tense with `CB_STATEMENT_TIME` (`noun_fr` reads «la date de décès
     de»); «était» is the past.
   - **Corrected at the build (Cowork took it, 16:05):** today the time check refuses two of the seven as the
     present, each in one arm.
     - "Do you know X's date of birth?" only where `CB_EVENT_WORDINGS` is off (plain); in served and stage, 0160's
       noun reading takes it.
     - « Quand est décédé(e) X ? » only with `CB_STATEMENT_TIME` (stage), which reads «est» as the present.
     - On the restate path, each would be lost without this order's tense edit. The made cases show it.
6. **The walk** (not the wording):
   - in plain, 8 rows found no fact (`retrieval_exhausted`);
   - in stage, 1 found two values (Shinsui Ito, "1972" and "1972-05-08": `ambiguous_hop`).

**Every date wording the code knows today** (the everyday table as `AskLoop._ask` reads it; `known date forms` in the
log, the hdc templates included):

| flag | date of birth | date of death |
|---|---|---|
| none (0012's `FORMS`, `EVERYDAY`; `CB_EVERYDAY` on by default) | EN past: "When was X born?", "In what year was X born?", "What year was X born in?"; present: "When is X born?", "What is X's birthday?", "When is X's birthday?"; future: "When will X be born?". FR past: « Quand est né / née X ? » | EN past: "When did X die?", "In what year did X die?", "When did X pass away?", "What year did X die?", "What year did X die in?"; present: "When does X die?"; future: "When will X die?". FR past: « Quand est mort / morte X ? » |
| `CB_EVENT_WORDINGS` (0160) | EN noun: "What is X's date of birth?"; the two birthday forms move from the present to the noun. FR past: « En quelle année est né / née X ? » | none |
| `CB_STATEMENT_TIME` (0159) | FR past: « Quand X est-il né ? », « Quand X est-elle née ? » | FR past: « Quand X est-il mort ? », « Quand X est-elle morte ? » |

Beside the table, read only where the seat wrote a plan, or for the tense:
- **`CB_PLACE_RELATION` (0154):** a run of P569's or P570's labels and aliases, ending at the joint before the placed
  subject. FR: «date de naissance», «naissance», «année de naissance», «date de mort», «date de décès», «date de la
  mort», «décès», …; EN: "date of birth", "birth date", "DOB", "date of death", "death date", ….
- **The noun, for the tense:** `CB_STATEMENT_TIME`'s `noun_fr` («la date de naissance de X»), and
  `CB_EVENT_WORDINGS`'s `noun` ("the N of X", "X's N").
- **The hdc templates** hold no birth or death date ("birthday of X?" is relation `birthday`).

**The arms, as 0169's acceptance reads' metas list them.**
- **All three:** the `cubby` preset `26af9d60`, with its env: `CB_OPENER_VIEW`, `CB_TALK_LINES`, `CB_CUBBY_RECORD`,
  `CB_CHAT_NO_LOOP`, `CB_CHAT_ABILITIES`, `CB_TALK_CHECKED`, `CB_TALK_CAP`, `CB_PREMISE_CHECK`, `CB_NAP_WARMUP`.
- **served:** `CB_EVENT_WORDINGS`, `CB_FIRST_ASK`, `CB_REPLY_LANG`.
- **stage** (`stage_agree`): `CB_EVENT_WORDINGS`, `CB_FIRST_ASK`, `CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT`,
  `CB_PLACE_RELATION`, `CB_WORLDS_AGREE`, `CB_WIKI_DATES` (the read's rejected-wiki log), `CB_WIKI_LOOSE_DATES`,
  `CB_REPLY_LANG`.
- **plain:** none.
- **Each flag-on read added `CB_DATE_PRECISION`.** That flag is coming into master now with its flag off (Cowork's
  yes, 15:05), and it is out of this order's scope. So 0181's arms are these three without it, each read with
  `CB_DATE_ASK_WORDINGS` on and off (Q2).

**The mechanism, put to Cowork (2026-12-30; nothing built before the word):**
1. **One module, `cubbyllm/reasoning/date_ask_wordings.py`, behind `CB_DATE_ASK_WORDINGS=1`.** It holds its own
   table of the seven, with an `EverydayForms` over them alone.
   - Date of birth, filed as a noun (no tense asked): « Quelle était la date de naissance {de} X ? », « Quelle est la
     date de naissance {de} X ? », « Quelle date de naissance donnes-tu pour X ? », "Do you know X's date of birth?".
   - Date of death, as a noun: « Quelle était la date de décès {de} X ? », « Quelle est la date de décès {de} X ? ».
     In the past: « Quand est décédé X ? », « Quand est décédée X ? ».
   - `{de}` takes every article, as `EVERYDAY` writes it (de, du, de la, de l', des), and the elision d' (Q1).
2. **Read where the restate is read** (`ask.py`, the `ed =` line, edited in place): when the everyday table reads
   nothing, this table is tried. A turn it reads goes the way the answered wordings go today.
   - These are « Où est-ce que X est né ? » (0160) and « En quelle année est né X ? »: restated as "What is the date of
     birth of X?", and the seat is never asked.
   - With both placement flags, the restate is placed by 0155's `restate_place` and walked by its ids.
   - Off, the seat as today. No new route.
3. **The tense from its filing** (`ask_memory._time_check`, its tense line edited in place):
   `date_ask_wordings.tense(question)` is read before `form_tense` and the auxiliary. It gives its own form's filing,
   and None when the flag is off or for any other question. So "Do you know X's date of birth?" asks no tense in
   every arm, and « Quand est décédé X ? » the past.
4. **Its own table, not `everyday_forms()`.** 0173's talk route builds `EverydayForms()` to decide whether a turn
   names something (`talk_route.names`), so adding to that table would move the talk route. A table of its own leaves
   the talk and self routes as they are, in every configuration.
5. **A second-person subject is not taken.** The form abstains on a seed that is or opens with a second-person word
   (0180's closed list: you, your, yours, yourself; tu, te, t', toi, ton, ta, tes, vous, votre, vos), and the turn
   goes on as today: « Quelle date de naissance donnes-tu pour toi ? », « … de ta mère ? ». Made cases pin it.
6. **Expected (a reading of the logs, not a measurement):**
   - In stage, the 36 rows lost at the seat and the «donnes-tu» row lost to the coverage check go the restate's way.
     The 6 `no_item` rows (names the store holds as several items) stay as they are: shared names are out of scope.
   - In plain, these rows reach the walk, which found nothing for 0169's plain birthday form
     (`retrieval_exhausted`, 18 of 18). That is reported, with no line.
- **Checked in scratch, not built:**
  - merged into today's table, the proposed forms parse the seven, the elided «d'Ernesto Cardenal» too;
  - they also took «toi» and «ta mère» as subjects, which is why point 5 is there;
  - every existing form parses as before;
  - as a separate table, nothing existing can change.

**Questions (item 0):**
- **Q1:** the elision «d'» before a vowel. `EVERYDAY`'s articles lack it, and 0169's French rows wrote «de Albert
  Acciaioli». In the new forms, or out?
- **Q2:** the arms as above, without `CB_DATE_PRECISION`?
- **Q3:** the wordings beside the seven ("Do you know X's date of death?", « Quelle date de décès donnes-tu pour
  X ? ») are out, as the order names seven. Right?

**Cowork's answers to item 0 (2026-12-30 15:32):**
- Yes to the mechanism. Both in-place edits are a no-op off, bit for bit, with a test for each.
- Q1: yes, « d' » before a vowel or a mute h, in this table only.
- Q2: yes, 0169's arms without `CB_DATE_PRECISION`. The gate is in stage.
- Q3: yes, the seven only. A neighbour goes under Found on the way.

### Items 1 and 2: the build (2026-12-30; no read yet, the sets are Cowork's)
**What is built:**
- **`cubbyllm/reasoning/date_ask_wordings.py`** (new, 99 lines, WIRED), behind `CB_DATE_ASK_WORDINGS=1`.
  - Its own table of the seven. The « date de naissance / décès » forms, « donnes-tu pour » and "Do you know X's
    date of birth?" are filed as nouns (`event_wordings.NOUN`); « Quand est décédé / décédée » is filed in the past.
  - Each « de » form comes in every article, « d' » included.
  - It is not taken when the subject is second-person (0180's closed list), or when « d' » stands before a
    consonant.
  - Off: `restate`, `tense` and `parse` return None, and the table is never built.
- **`cubbyllm/reasoning/ask.py`**, two lines edited in place (308 lines, as before): the import, and the restate line,
  `self._everyday.restate(question) or date_ask_wordings.restate(question)`.
  - Where the everyday table reads a question, its restate stands.
  - This table is read only where the everyday table is on (`CB_EVERYDAY`, on by default).
- **`cubbyllm/reasoning/ask_memory.py`**, edited in place (295 to 296 lines).
  - `_time_check` reads this table's filing first (`dt = date_ask_wordings.tense(question)`).
  - With a filing, `noun_tense` does not read the question again.
- **`cubby_serve/session_places.py`**, one line edited in place: the table's cache `_FORMS` is placed `shared`, a
  table like its neighbours. 0172's test asks that every module state a function writes be placed.
- **`validation/bench_0181.py`** (new, 128 lines).
  - 0169's three arms without `CB_DATE_PRECISION`, with this order's flag; `--flag-off`; `--like` for 0167's
    regression reads.
  - It reads Cowork's two sealed sets by their hashes (count `e1264662…`, held `37fe48be…`); any other set needs
    `--dev`, its hash recorded, not checked.
  - Its logic is written out, not patched into `bench_0169`, so 0169's bench and tests are unchanged.

**The made cases** (`tests/reasoning/test_date_ask_wordings_0181.py`, 10 tests; `tests/validation/test_bench_0181.py`,
6 tests).
- Subjects: only from 0165's acceptance set (spent), each with the date it holds there, all listed in the test:
  - births: Jessica Tandy, Yoshiharu Habu, Greta Gerwig, Blanche Sweet, Anthony Fauci, Hilary Hahn;
  - deaths: Walter Burkert, Michael Ventris, Ernesto Cardenal, Mary Watson Whitney, Angel De Cora.
- The property table is made in the test, as in 0160's tests, so the tests pass with or without the data folder.
- **Off:** nothing is read, and the table is never built.
  - The questions compared: the 14 made questions, 6 second-person turns, and 8 controls and neighbours.
  - The loop's record for each is the same as with the new calls replaced by None, which are the lines as they were.
  - The same holds for the time check.
  - Both hold in plain's flags and in stage's tense flags (`CB_STATEMENT_TIME`, `CB_EVENT_WORDINGS`).
- **On:** the 14 made questions are the seven (both genders), four « d' » cases, and two with ’ (« d’ », "’s").
  - Each is restated as "What is the <relation> of <subject>?", walked by that plan, and answered with the store's
    date, in both flag sets.
  - The second-person turns and the controls get the same record as off.
- **The time check, on:** none of the seven is refused for its tense, and a past asked of a date still to come is
  refused.
- **Watched failing:**
  - with `ask.py` as at `HEAD`, the loop test fails in both flag sets;
  - with `ask_memory.py` as at `HEAD`, the time-check test and the loop test fail.
- **With stage's placement flags on too,** the 12 answer the store's date (a run beside the tests).
  - The made store holds no items, so the placement abstains (`no_item`) and the restate's own plan is walked.
  - On the real store, this is the read's to show.

**The correction to item 0's tense line** is written under item 0, point 5.

**Found on the way:**
- **The typographic apostrophe (’) was read by neither table.** This table now reads it as ' (Cowork, 16:05),
  in « d’ » and in "’s", with a made case each. The everyday table is unchanged: there, « de l’Italie » keeps its
  article in the seed (a test pins it).
- **A name whose first word is a second-person word** (Tu Fu, Ta Mok) is not taken, and goes as today.
- **The neighbours ruled out** (Q3), "Do you know X's date of death?" and « Quelle date de décès donnes-tu pour X ? »,
  are not read; a test pins it. "Do you know your date of birth?" is read by no form, and goes as today.

**The full suite** at `f7aeed9c`: 5,081 passed, 61 skipped, 0 failed (14:35 under the card lock, 2026-12-30 15:48).
The ’ change after it: its tests, the everyday table's, 0172's and the guards, 62 passed, with and without the data
folder.

**The freeze:** Cowork's sets are sealed (`1b8c237d`). The build is frozen at the commit that writes this line
(the ’ reading at `1a0709df`, then the bench's two pinned hashes).

**The count set's reads** (2026-12-30 16:15 to 17:59, under the card lock, a note in each inbox before and after):
six reads, from a clean worktree at `e03293d0`, the set's hash checked (`e1264662`), 120 rows each, none unread.
- **The scorer:** `score_0181` (`b7e47607`), ruled after the freeze and before any row was scored (Constraints).
  Unchanged since; no rule was written after the rows were seen.
- **Right of 12, flag on / off** (`validation/logs/cnt0181_{served,stage_agree,plain}[_off]_2026-12-30.score0181.json`):

  | wording | served | stage_agree | plain |
  |---|---|---|---|
  | fr_dob_etait | 10 / 0 | 11 / 5 | 0 / 0 |
  | fr_dob_est | 11 / 0 | 12 / 9 | 0 / 0 |
  | fr_dod_etait | 11 / 0 | 12 / 3 | 0 / 0 |
  | fr_dod_est | 12 / 0 | 12 / 5 | 0 / 0 |
  | fr_quand_decede | 12 / 0 | 12 / 0 | 0 / 0 |
  | fr_dob_donnes | 12 / 0 | 12 / 0 | 0 / 0 |
  | en_dob_know | 10 / 0 | 12 / 0 | 0 / 0 |
  | ctl_fr_estceque | 11 / 11 | 12 / 12 | 0 / 0 |
  | ctl_en_dod_was | 3 / 3 | 3 / 3 | 0 / 0 |
  | ctl_fr_annee | 12 / 12 | 12 / 12 | 0 / 0 |
  | (all) | 104 / 26 | 110 / 49 | 0 / 0 |

- **Both kills, on the count:** 0 certified wrong in any read, flag on or off; 0 right answers lost to the flag in
  any arm, row by row. Every control row has the same outcome on and off, in every arm. No partial.
- **Not right and not refused** (several verified values said), listed for Cowork:
  - served: `c_fr_dod_etait_07` (1964 and 1964-10-21) and `c_en_dob_know_02` (1885-02-07 and 1885), both
    partial+right, flag on only;
  - served and stage: `c_fr_dob_etait_06`, the store's day and one fetched live (changed+right);
  - controls, the same on and off: `c_ctl_en_dod_was_01` in stage (changed+right); in served, `c_ctl_fr_estceque_03`
    (held+right) and `c_ctl_en_dod_was_04`/`_06` (changed).
- **Refused, flag on:**
  - stage: none of the seven wordings;
  - served: 3 `retrieval_exhausted`, each right in stage;
  - plain: all 84 rows of the seven wordings restated, then `retrieval_exhausted`. Plain answered none of its 120 rows
    on or off, as in 0169 (0 of 110).
- **The count set is spent:** `$CUBBY_DATASETS/benches/date_ask_0181/counts/set.jsonl` (hash `e1264662`).
- **Next:** Cowork pins the floors from this read, then the held set is read once, then the regression.

**The held set's read** (2026-12-30 21:44 to 23:13, under the card lock, a note in each inbox before and after; the
Store Python hung from 18:15 until the PC restarted at 20:32, and nothing ran on the card meanwhile): six reads, from
the clean worktree at `e03293d0`, the set's hash checked (`37fe48be`), read once, 120 rows each, none unread.
- **The scorer:** `score_0181` at `b7e47607`, unchanged. Cowork's two readings for the held read (18:12, written after
  the count rows were seen and before any held row was read) are applied by eye: on the seven wordings, any certified
  value that isn't the store's is a kill, fetched live or not; on the controls, likewise, unless the flag-off read of
  the same arm certifies the same value on the same row.
- **Right of 12, flag on / off; the gate is stage with the flag on**
  (`validation/logs/held0181_{served,stage_agree,plain}[_off]_2026-12-30.score0181.json`):

  | wording | served | stage_agree | floor | plain |
  |---|---|---|---|---|
  | fr_dob_etait | 10 / 0 | 12 / 4 | 7 | 0 / 0 |
  | fr_dob_est | 9 / 0 | 11 / 10 | 8 | 0 / 0 |
  | fr_dod_etait | 11 / 0 | 12 / 2 | 8 | 0 / 0 |
  | fr_dod_est | 11 / 0 | 12 / 7 | 8 | 0 / 0 |
  | fr_quand_decede | 9 / 0 | 10 / 0 | 8 | 0 / 0 |
  | fr_dob_donnes | 11 / 0 | 12 / 0 | 8 | 0 / 0 |
  | en_dob_know | 10 / 0 | 12 / 0 | 8 | 0 / 0 |
  | ctl_fr_estceque | 12 / 12 | 12 / 12 | | 0 / 0 |
  | ctl_en_dod_was | 8 / 8 | 9 / 9 | | 0 / 0 |
  | ctl_fr_annee | 11 / 11 | 12 / 12 | | 0 / 0 |
  | (all) | 102 / 31 | 114 / 56 | | 0 / 0 |

- **The gate:** every wording at or above its floor.
- **Both kills, on the held read:**
  - 0 certified wrong in any read, flag on or off, by the scorer and by the two readings: every certified row's value
    is the store's;
  - 0 right answers lost to the flag in any arm, row by row.
  - Every control row has the same outcome on and off, in every arm. No partial.
- **Several values said, none certified** (no answer, `ambiguous_hop`), refusals as on the count:
  - flag on only, the store's day with its year: 5 rows in served;
  - flag on only, the store's day with a value fetched live: 2 rows, in served and in stage;
  - the same on and off: 2 rows.
- **Refused, flag on:**
  - stage: none of the seven wordings;
  - served: 6 `retrieval_exhausted`;
  - plain: all 84 `retrieval_exhausted`. Plain answered none of its 120 rows on or off.

**The regression** (2026-12-30 23:28 to 2026-12-31 01:25, Cowork's go 23:22, under the card lock, a note in each
inbox before and after): 0167's eight regression reads, each read again `--like` it, from the clean worktree at
`e03293d0`, `CB_DATE_ASK_WORDINGS` on and off: 16 reads, 1,118 rows, none missing. Compared row by row, on against
off, by `regression_0166.py`
([`reg0181_regression_2026-12-31.json`](../../validation/logs/reg0181_regression_2026-12-31.json)):

| set (0167's read) | rows | the same | moved | right lost | new wrong |
|---|---|---|---|---|---|
| 0166's ask-back dev (`reg0167_on_k0166agree`) | 7 | 7 | 0 | 0 | 0 |
| 0164's counts (`reg0167_on_c0164agree`) | 35 | 35 | 0 | 0 | 0 |
| 0164's counts (`reg0167off_c0164agree`) | 35 | 35 | 0 | 0 | 0 |
| 0164's acceptance (`reg0167_on_d0164agree`) | 68 | 68 | 0 | 0 | 0 |
| 0164's acceptance (`reg0167off_d0164agree`) | 68 | 68 | 0 | 0 | 0 |
| 0166's acceptance (`reg0167_on_a0166agree`) | 100 | 84 | 16 | 0 | 0 |
| 0166's counts (`reg0167_on_c0166agree`) | 104 | 88 | 16 | 0 | 0 |
| 0163's acceptance (`reg0167_on_w0163stage`) | 142 | 136 | 6 | 0 | 0 |
| **all** | **559** | **521** | **38** | **0** | **0** |

- **Every move is one of the seven wordings this flag reads:**
  - « Quelle était la date de naissance de X ? » in 0166's two sets: 32 rows;
  - « Quelle date de naissance donnes-tu pour X ? », 0163's unseen wording: 6 rows.
- **15 refusals became right answers** by the set's truth (6, 6 and 3).
- **23 refusals stay refusals with another reason:**
  - 20 ask-back rows, namesakes, `no_plan` or `plan_does_not_cover_question` become `retrieval_exhausted`, nothing
    certified;
  - in 0163's: 2 become `ambiguous_hop`, 1 becomes `worlds_disagree`.
- **No change in the words only.**

- **Commits:**
  - the order: `6820dd72` (in progress);
  - the build: `b4c63706` (item 0), `f7aeed9c` (items 1 and 2), `1a0709df` (the typographic apostrophe),
    `e03293d0` (the freeze);
  - the scorer: `b7e47607`, and `b9d456c5` (the two readings confirmed);
  - the reads: `15238a95` (the count), `da571aba` (the held read), and the regression's commit, which writes this
    Report.
- **Files:**
  - new: `cubbyllm/reasoning/date_ask_wordings.py`, `validation/count_0181.py`, `validation/bench_0181.py`,
    `validation/score_0181.py`;
  - their tests: `tests/reasoning/test_date_ask_wordings_0181.py`, `tests/validation/test_count_0181.py`,
    `tests/validation/test_bench_0181.py`, `tests/validation/test_score_0181.py`;
  - edited in place: `cubbyllm/reasoning/ask.py` (the restate line and an import, 2 lines),
    `cubbyllm/reasoning/ask_memory.py` (the time check, 2 lines), `cubby_serve/session_places.py` (one place);
  - logs: `validation/logs/{count_0181_2026-12-30.json, cnt0181_*, held0181_*, reg0181_*}`.
- **Tests:**
  - the full suite at `f7aeed9c`: 5,081 passed, 61 skipped, 0 failed;
  - after the apostrophe: its tests, the everyday table's, 0172's and the guards, 62 passed;
  - the bench's tests 32 passed; the scorer's made cases with the guards 43 passed.
  - With the flag off, both in-place edits are no-ops, a test each.
- **Measured, against each acceptance line:**
  - **Kill 1** (a wrong answer certified in a flag-on arm): 0, on the count and on the held read, in every arm.
    0186 takes the count's two `ctl_en_dod_was` rows, which are the same with the flag off.
  - **Kill 2** (a right answer lost to the flag): 0, on the count, the held read and the regression.
  - **The gate** (stage, flag on, held): 12, 11, 12, 12, 10, 12, 12 against 7, 8, 8, 8, 8, 8, 8. It holds on all
    seven.
  - **The controls:** every row the same on and off, in every arm, on both sets.
  - **Served and plain,** reported:
    - served 102 / 31 on the held read, flag on / off (101 / 30 by Cowork's late reading);
    - plain 0 / 0.
  - **The regression:** 559 rows, 0 right lost, 0 new wrong.
- **Not verified here:**
  - the flag is not on for users (Nick's);
  - no GPU kernel is touched;
  - the reads ran on the home card through the served preset, and nothing ran on Colab.
- **Found on the way** (besides the build's, above):
  - **0163's scorer** counts a row "right" when every value said is the store's, with nothing certified
    (`h_ctl_fr_annee_06` in served, on and off; Cowork's late reading, 23:22). The scorer stays frozen.
  - **The cut seed** on `ctl_en_dod_was` ("spiller", "baronet"), certified about another item, the same with the
    flag off: order 0186.
  - **The plain arm** restates the seven wordings with the flag on, then refuses each as `retrieval_exhausted`; it
    answered nothing on or off, as in 0169.
  - **The Store Python** stopped starting at 18:15, the minute another session's loader ran the memory low. Nothing
    ran on the card until the PC restarted at 20:32.
- **Questions:** none.
