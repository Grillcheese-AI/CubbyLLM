# 0169 — A date is said at the precision the store holds, never finer
status: in progress (Code A, 2026-12-27); taker: Code A; next: items 1, 2 and 4 behind `CB_DATE_PRECISION` (Cowork's ruling, 07:10), made cases first
written: 2026-12-26 by Cowork · follows: 0167 (found on the way, its dev read) · hypothesis: none (the fetch path's dates)

## Why
0167's dev read found that, with 0167's flag off, Cubby certified "1101" as Dobrodeia of Kyiv's year of birth. The
Wikidata store holds that date at **century** precision (`timePrecision` 7, written `1101-01-01`): the 12th century.
- **The answer came through the store's fetch path** (`fetched` wikidata, placed by name), not through any flag of
  0163, 0164 or 0167. How often the path does this is not known.
- **Why it matters:** Wikidata writes a century, a decade or a year as a full date ("1101-01-01" for "12th century",
  "1950-01-01" for "1950s"). If the precision is dropped, Cubby says a day or a year that no source holds, certified.
  That is a wrong answer stated with confidence, the thing SERA exists to stop.
- **What it brings:** Cubby says "in the 12th century" when that is all that is known, and never invents the rest.
- **In plain words:** if the record only says "1100s", Cubby doesn't say "1101".

## Build (Code A)
0. **The count first, from the logs only** (no read, no card). Over every read since 0158: each certified date
   answer, its source (the store's fetch, the boot store, the wiki world), the precision its source held, and the
   precision of the reply. Count the replies finer than their source, by source and by precision (century, decade,
   year, month). Say where in the code the precision is read and where it is lost. Give 20 rows.
1. **One rule:** a date is said at its source's precision or coarser: a day, a month, a year, a decade ("the 1950s" /
   « les années 1950 »), a century ("the 12th century" / « le XIIe siècle »). Both languages.
2. **Truth at the store's precision:** the scorers that compare a date with the store compare at the store's
   precision, so a year inside a century counts as right only as the century.
3. **Flag or no flag:** if the count shows the precision is lost only in the reply's words, Cowork may rule the fix
   goes in without a flag (it turns a wrong into what the store holds). If it changes which answer is chosen, one new
   flag, off for users. Cowork rules on the count.
4. **Made cases first:** a century, a decade, a year, a month and a day from the store, each said at its precision in
   each language; a store date at century precision never said as a year.

**Cowork's rulings on item 0's count and on the design** (2026-12-27, 07:10 and 07:16; written before the freeze and
before any draw):
- **Item 3 (07:10): one new flag, `CB_DATE_PRECISION`, off for users.** The precision is lost where the fact's
  sentence is written, before an answer is chosen. Off: `time_obj` and every reply as today, bit for bit, and the
  regression with it off shows 0 changes. On: `time_obj` keeps the store's precision and the sentence says it, in both
  languages, BC included; both callers get it. Turning it on is Nick's, after the read.
- **Item 2 (07:10):** truth at the store's precision for this order's reads from now on; past verdicts stand, nothing
  is re-scored.
- **The design (07:16):** `date_precision.said` and `fr`, the flag in `time_obj`, Wikidata's century count (1101 is
  in the 12th century, 1800 in the 18th).
- **A. The French (07:16):** the record's language, through 0166's `reply_lang.of`. With `CB_DATE_PRECISION` alone
  both languages get the English form; the French rows' arms carry `CB_REPLY_LANG` too. The first kill holds in every
  arm and language.
- **B. The worlds check (07:16), under the flag only:** `as_date` and `date_kind` read the new forms with their
  precision. Two worlds agree when their dates agree at the coarser of the two precisions (1108 and "the 12th
  century" agree at the century), and what is said is the coarser form. It ranks no source. Made cases first: a
  century against a year inside it and one outside it, a decade against a day, and BC. The rows that went through
  this path are listed apart in the Report. Off: the check as today, bit for bit.
- **C. The BC year (07:16), under `CB_DATE_PRECISION`:** the store path's literal follows the RDF dump's numbering
  (`-0271` is 272 BC), so today it says "271 BC". Under the flag it says the right year; off, as today. Count from
  the logs the certified answers that carry a store-path BC year. Made cases: 1 BC, 272 BC and a BC century.
- **Correction of B (Cowork, 07:34): never finer than the store holds.** "Never finer than either world holds"
  (07:16) was wrong: it would cut every store day to a year wherever the wiki world holds only the year. The rule is
  the order's own truth, and it ranks nothing, since the two worlds must still agree at the coarser precision for
  anything to be said:
  - store day, wiki year, answer the store's day: the day is said;
  - store century, wiki year inside it: the century is said;
  - store century, wiki year outside it: refused.
- **Q2 (Cowork, 07:34): the boot store's `say_time`, under `CB_DATE_PRECISION`.** The same defect and the same rule
  as C: under the flag it reads `-0271` as 272 BC and never says a year "0"; off, as today. Made cases: 1 BC, 272 BC
  and year 0's literal. Its refusal of anything coarser than a year stays: a refusal, not a finer date. Saying a
  century from the boot store is a later choice, not this order's.
- **C, amended from live items (Cowork, 07:52).** The one-year shift holds at year precision or finer: the store's BC
  year is one higher than the live item's in 25 of 25 (`-0271` is 272 BC). At millennium, century and decade the
  store's digits are the live JSON's own, in 33 of 33 (`-0200` at century precision is the 2nd century BC). So the
  shift applies at year precision or finer only. The logs' count stands: 0 certified answers on a store-path BC year.
- **Found on the way (Cowork, 07:52: for the store-hygiene order, with the 17 rows and Suzuki):** the store's Julian
  days are Gregorian-converted (another day than the live JSON's in 15 of 15; year and month the same), so the store's
  read by id can certify one day and the fetch path another for one Julian fact. Here the agreeing rule drops those
  subjects, and they are counted.
- **The freeze (Cowork, 07:52, both notes):**
  - **The pool:** one pass over order 0109's dump of the store: humans with an EN or FR page and one truthy value of
    the property. Subjects with several values are left out (a pick between values is not this order's) and counted.
  - **The classes:** century, decade, year, month, day, in EN and FR; **the millennium a reported line:** 5 rows a
    language in each draw, no floor, the first kill holding on it.
  - **The draw:** salted; each row's store truth frozen; its name placing that one item in the store; the agreeing
    rule against the live item; a wording its sex lets it take; every drop counted and listed
    (`validation/builders/precision_set_0169.py`).
  - **The wordings:** EN `birthday_what`, `dob_poss`, `dod_poss` (0162); FR `f_annee` (0162/0159), `fr_dob_etait`,
    `fr_dod_est`, `fr_dod_etait` (0165). A century answer to `f_annee` is at its precision, not a kill.
  - **The arms** (`validation/bench_0169.py`), each read with `CB_DATE_PRECISION` on and off: **served** (0162's,
    with `CB_REPLY_LANG`); **stage** (`stage_agree`: 0162's stage with 0163's, 0164's and 0167's flags, and
    `CB_REPLY_LANG`); **plain** (the served preset with `CB_DATE_PRECISION` alone, nothing else on: what changes for
    users if only this flag is turned on; reported, no floor, both kills holding on its flag-on read).
  - **The kills are judged on the flag-on reads.** The flag-off reads are the baseline: their finer dates and wrongs
    are listed by row, not counted as kills.
  - **The counts draw:** my salt, 5 rows a class and language; read in the six arms (three, on and off); the floors
    to Cowork before the acceptance draw with Cowork's salt.
  - **The regression, flag on:** the six acceptance sets of 0162 to 0167, each read `--like` its latest read before
    this order, matched by hash (891 turns, six separate runs). **The off line:** 0164's and 0167's sets with the
    flag off (every row a date). Compared by `validation/regression_0169.py`.
  - **Reported, no ruling:** `birthday_what` rows met by a store date at year, decade or century, apart by class (a
    birthday asks for a day, so a refusal there is not a miss of this order).

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a date said finer than its source holds it, one.**
- **Kill: a wrong answer certified, one,** with truth as the store's value at the store's precision.
- **The set:** subjects whose store date is at century, decade or year precision, and some at day precision, asked
  in 0162's wordings in both languages; each said at its precision or refused, at least the floor.
- **The draw keeps only agreeing subjects** (Cowork's rule, 2026-12-27 07:10, written before the freeze and before
  any draw): the set keeps only subjects whose store date and live item agree on the asked property at the store's
  precision. It is checked at the draw from the item alone, with no reply read. The subjects this drops are counted
  and listed. Why: where the live item and the store disagree by a day or a year (item 0's 13 id-read rows), the
  second kill would trip for a cause that is not this order's; which of the two is right is Nick's to rank (0163's
  ground).
- **Regression row by row,** against the latest read of each set before this order: no right answer lost, no new
  wrong, every change listed by cause. A row that changes from a finer date to its true precision is listed as a
  change by the rule.
- **If it passes:** a flag, if any, stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No precision is guessed: it is the store's own.
- Rules written after a row was seen are counted and listed.

## Out of scope
- Near-spelled names taken as the same subject (0167's D. T. Suzuki row): a hygiene order of its own.
- Turning any flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
### Item 0: the count (2026-12-27, from the logs only: no read, no card)
**Over:** the 118 reads since 0158 (dated 2026-12-25 on) on `origin/agent-c` at `b78d8fdc`, which holds master's
too.
- Each read row was matched to its set row by id and text: all 7,291 matched.
- Each certified date answer was checked against the Wikidata store's statements of the row's item and property,
  through the store's client, read only.
- Log: [`count_0169_2026-12-27.json`](../../validation/logs/count_0169_2026-12-27.json); tool:
  `validation/count_0169.py`.

- **7,291 certified date answers; 11 said finer than the store holds them.** All 11 are birth or death dates of 5
  subjects, in 0164's and 0167's reads.
- **By source** (the store's precision → the reply's):

  | source | at its precision or coarser | finer than the store | the answer is no statement of the store's | the store holds no date |
  |---|---|---|---|---|
  | live facts (the fetch's sentence) | 2,099 (day → day 2,093, year → year 6) | **5**: century → year 4, month → day 1 | 0 | 0 |
  | id read (0157's read by id, live) | 4,606 (day → day 4,596, year → year 10) | **6**: century → year 4, decade → year 2 | 13 | 0 |
  | wiki world (`CB_WIKI_DATES`, `CB_WIKI_LOOSE_DATES`) | 278 (day → day 269, day → year 2, month → year 1, year → year 6) | 0 | 3 | 4 |
  | boot store | 276 (day → day 270, year → year 6) | 0 | 1 | 0 |

- **The 11, by precision:** century said as a year, 8 (Dobrodeia of Kiev's "1101" 4, Dutty Boukman's "1800" 2,
  Marsilius of Inghen's "1335" 2); decade said as a year, 2 (Liutprand's "0680"); month said as a day, 1 (Gediminas's
  death, "1341-12-01", held as December 1341). None was at millennium precision.
- **None was scored wrong.** Their reads' scorers had no truth for 10 ("answered from the store, no truth",
  "answered a date, no truth"). They scored Gediminas's day right: it matches the store's literal, and the
  precision was not compared. Item 2 is that comparison.
- **Where the precision is read and where it is lost:**
  - **Lost, in one place:** `cubbyllm/sources/wikidata_times.py:12`, `time_obj(ts, prec)`, returns `ts[1:5]`, the
    year of the literal, for every precision of 9 or coarser. So a century (7), a decade (8) or a millennium (6) is
    said as the year Wikidata writes it with ("+1101-01-01" → "1101"). At month precision (10) it returns
    `ts[1:11]`, the literal's day digits ("1341-12-01"). A BC date drops the precision too ("272 BC").
  - **Its two callers** are the 11 rows' two sources:
    - `cubbyllm/sources/wikidata.py:271`, the live source's facts: the 5 "live facts" rows;
    - `cubbyllm/reasoning/id_read.py:95`, 0157's read by id, under `CB_PLACE_SUBJECT` and `CB_PLACE_RELATION`: the
      6 "id read" rows, all in 0167's stage arm.
  - **The precision is lost where the fact's sentence is written** ("1101 is the date of birth of …"), before
    anything chooses or says an answer. So every reader of the sentence sees the year: the template, the gate, the
    walk and the VM. It is not lost only in the reply's words.
  - **Read and kept:**
    - The store's own path, `cubbyllm/worlds/wd_store_values.py`'s `say_time`, says nothing coarser than a year (it
      returns None): the boot store's 276 hold no finer answer.
    - `wd_store_names.qual_year` refuses a qualifier coarser than a year.
    - `wd_store_statements._times` keeps the precision beside the literal.
    - The store's client keeps it: `cubby_serve/board/store_client.py`, `relation_store().statements`.
    - `reasoning/statement_time.at_precision` writes an end coarser than a year as "YYYY-00-00". That is the tense
      read (ended or not), not said.
- **20 rows** (the 11, then 9 others; the store's literal with its precision):

  | read | subject | property | said | the store holds | source | verdict |
  |---|---|---|---|---|---|---|
  | `acc0167_stage_agree_2026-12-26` | Dutty Boukman | P569 | 1800 | +1800-01-01 (7) | id read | finer |
  | `acc0167_stage_agree_2026-12-26` | Liutprand, King of the Lombards | P569 | 0680 | +0680-01-01 (8) | id read | finer |
  | `acc0167_stage_agree_2026-12-26` | Marsilius of Inghen | P569 | 1335 | +1335-01-01 (7) | id read | finer |
  | `acc0167_stage_agree_off_2026-12-26` | Dutty Boukman | P569 | 1800 | +1800-01-01 (7) | id read | finer |
  | `acc0167_stage_agree_off_2026-12-26` | Liutprand, King of the Lombards | P569 | 0680 | +0680-01-01 (8) | id read | finer |
  | `acc0167_stage_agree_off_2026-12-26` | Marsilius of Inghen | P569 | 1335 | +1335-01-01 (7) | id read | finer |
  | `acc0167_stage_agree_off_2026-12-26` | Gediminas | P570 | 1341-12-01 | +1341-12-01 (10), +1341-01-01 (9) | live facts | finer |
  | `cnt0164_served_2026-12-26` | Dobrodeia of Kiev | P569 | 1101 | +1101-01-01 (7) | live facts | finer |
  | `cnt0164_stage_2026-12-26` | Dobrodeia of Kiev | P569 | 1101 | +1101-01-01 (7) | live facts | finer |
  | `dev0167_spent_stage_agree_off_2026-12-26` | Dobrodeia of Kiev | P569 | 1101 | +1101-01-01 (7) | live facts | finer |
  | `reg0167off_c0164agree_2026-12-26` | Dobrodeia of Kiev | P569 | 1101 | +1101-01-01 (7) | live facts | finer |
  | `acc0164_stage_2026-12-26` | Juan Ramón Jiménez | P569 | 1881-12-23 | +1880-12-23 (11) | id read | not the store's |
  | `dev0155_l0150_stage_2026-12-25` | Crisel Consunji | P569 | 1984-09-02 | +1984-08-31 (11) | id read | not the store's |
  | `dev0158_r0157_new_2026-12-25` | Prince Prisdang | P569 | 1852-02-23 | +1851-02-23 (11) | id read | not the store's |
  | `reg0158_r0156_new_2026-12-25` | Debbie Pain | P569 | 1962-04-28 | +1962-04-29 (11) | id read | not the store's |
  | `dev0167_spent_stage_agree_2026-12-26` | Dobrodeia of Kiev | P569 | 1108 | +1101-01-01 (7) | wiki world | not the store's |
  | `dev0167_spent_stage_agree_2026-12-26` | D. T. Suzuki | P570 | 1966-07-12 | +1966-06-12 (11) | wiki world | not the store's |
  | `dev0167_spent_stage_agree_2026-12-26` | Maharishi Mahesh Yogi | P569 | 1910 | +1917-01-12 (11), +1918-01-12 (11) | boot store | not the store's |
  | `dev0167_spent_stage_agree_2026-12-26` | Robert, 1st Earl of Gloucester | P569 | 1090 | +1090-01-01 (9) | wiki world | at its precision |
  | `dev0167_spent_stage_agree_off_2026-12-26` | Archilochus | P569 | 272 BC | -0271-01-01 (9) | live facts | at its precision |

- **Rules written after a row was seen** (counted and listed):
  - **A signed year counted as a date** (2026-12-27, after the first count, 7,287, was in the Report): the wiki
    world writes its BC year signed, "-0645" for Archilochus's "c. 645 BC" and "-0464" for Zeuxis's "c. 464 BCE". The
    first count did not take "-0645" for a date and left these 4 certified answers out (2 reads of 0167, 2 subjects).
    The store holds no date for either: neither is finer. The count is 7,291 with them.
  - **8 subjects placed by hand.** Their set rows have no item, and the store's name lookup does not find the
    set's spelling. They are Dobrodeia of Kiev, D. T. Suzuki, Robert of Gloucester, Simon de Montfort, Mary McCarthy,
    Harold Alexander, Ibrahim II of Ifriqiya and Matilda I of Boulogne (`HAND` in the tool).
  - **One BC year.** The store is built from the RDF dump, which numbers BC years from 0, so `-0271` is 272 BC.
    Without this rule, Archilochus's "272 BC" reads as no statement of the store's.
- **For the ruling (item 3):** the precision is lost where the fact is written, not only in the reply's words.
  - **Changing `time_obj`** changes the sentence of every fetched date coarser than a year, and of every month.
    In these reads that is the 11: the 10 said as a year from a century or a decade, and the month said as a day.
    The 16 fetched at year precision stay as they are. It would reach both callers, with or without the placement
    flags.
  - **The 11 would then say a century, a decade or a month.** Whether that changes which answer is chosen (a
    question asking a year, met by a century) is not measured here.
- **Found on the way:**
  - **17 certified dates are no statement of the store's** (the last column of the table by source). There are 13
    by the id read, read live, where the live item and the store disagree: a day or a year off, for example Juan
    Ramón Jiménez's 1881 against the store's 1880, and Prince Prisdang's 1852 against 1851. There are 3 from the wiki
    world, among them 0167's D. T. Suzuki row (out of scope here), and 1 from the boot store, Maharishi Mahesh Yogi's
    "1910" against the store's 1917 and 1918.
  - Their reads' scorers did not count them wrong. Which truth those scorers used is not checked here. This is
    0163's ground, where two worlds disagree, and I leave it as found.
### Ruling C's count: certified answers that carry a store-path BC year (2026-12-27, from the logs only)
- **None.** Over every read in the logs (146; the 118 since 0158 among them), 5 certified answers carry a BC year:
  - 1 from the live facts, which read Wikidata's JSON (Archilochus's birth, "272 BC", the store's `-0271`: right);
  - 4 from the wiki world, its own signed year ("-0645" twice, "-0464" twice; above).
- None came by the store path: neither the id read's fallback to the store nor the boot store certified a BC year.
- So the fix changes no answer in these logs. It holds for a store-path BC year to come.
- Tool: a scratch scan over the read records' `answer`, `fetched` and `id_read`; its rows are the 5 above.

- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Questions:**
  - Cowork's ruling on the fix: a flag or none (item 3), on the count above.
