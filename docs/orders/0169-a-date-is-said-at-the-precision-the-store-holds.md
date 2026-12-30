# 0169 — A date is said at the precision the store holds, never finer
status: done (closed as read, not passed; Cowork, 2026-12-27, 12:46): one line missed, stage's French year, 2 of 4 (the French wording, the same flag off); both kills 0 in every arm, nothing lost to the flag; `CB_DATE_PRECISION` stays off, turning it on is Nick's; the branch local until agent-c comes into master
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

### Items 1, 2 and 4: the build, behind `CB_DATE_PRECISION` (off for users)
**On the branch `code-a/0169-precision`** (from `origin/agent-c` `b78d8fdc`, because `id_read.py` is only there; master
merged in; local until agent-c may come into master):
- **The flag:** `cubbyllm/sources/date_precision.py` (new, WIRED).
  - `said(literal, precision, rdf)` is the one rule: a day, a month, a year, a decade ("the 1950s"), a century ("the
    12th century", Wikidata's count), a millennium. BC is written "N BC". Coarser than a millennium, or no literal:
    None.
  - `fr` gives the French forms: « les années 1950 », « le XIIe siècle », « le IIe millénaire », « 272 av. J.-C. ».
    `in_french` puts them in a French record (ruling A, through 0166's `reply_lang.keep`; with the date flag alone
    both languages get the English form).
  - `read` parses the forms in either language. `within` meets a value with a store statement at the coarser of the
    two precisions.
- **The two callers:** `wikidata_times.time_obj` says `date_precision.said` under the flag; off, as before, bit for
  bit (a test over a grid of literals and precisions). Its callers: the live facts (`wikidata.py:271`) and 0157's
  read by id (`id_read.store_triples`, now passing `rdf=True`).
- **B, the worlds check, under the flag only** (`worlds_agree_precision.py`, new, WIRED, and `worlds_agree_rules`):
  - the store's date is kept at its own precision;
  - two worlds agree when their dates agree at the coarser of the two (new kind `finer`, no conflict);
  - never finer than the store holds (Cowork, 07:34): an answer finer than every store date it meets is said as the
    store's, noted in `worlds_agree["said at the store's precision"]`;
  - 0167's loose dates meet the same way (`wiki_loose_dates.kind`).
- **C and Q2, the BC year:** at year precision or finer the store's literal is in the RDF dump's numbering (`-0271`
  is 272 BC); coarser, its digits are the JSON's. Checked against live items: one higher in 25 of 25 at 9, 10 and
  11; the same digits in 33 of 33 at 6, 7 and 8. Cowork, 07:52: amended so. The boot store's `say_time` reads it so
  under the flag and never says a year "0".
- **`parts` is read only under the flag** (Cowork's 08:40 question). Its callers in `cubbyllm/` are each behind
  `P.on()`: `worlds_agree.py:138` and `:148`, `worlds_agree_rules.py:101` and `:113`, `wiki_loose_dates.py:171`.
  Outside `cubbyllm/`, only `score_0169` and `regression_0169` read it. So with the flag off, replies are unchanged
  bit for bit; only the scoring of the flag-off reads moved with the 00 fix below.
- **Item 2, the scorer:** `validation/score_0169.py`.
  - Each value said (0162's reader, plus a French reply that is a date of its own) is judged against the store's
    statements as the set froze them, at the store's precision: at, coarser, finer, outside, or not a date.
  - The kills are judged on flag-on reads only; a flag-off read is the baseline, listed by row (Cowork, 07:52, d).
  - The floors are kept by arm, class and language (`LINES`, Cowork's, 09:17).
  - `--off` gives the nothing-lost line (09:17).
  - The `birthday_what` line is reported.
- **The set:** `validation/builders/precision_set_0169.py`.
  - `pool`: one pass over order 0109's dump of the store, humans with an EN or FR page and one truthy P569 or P570:
    566,086 rows, the days one in fifty.
  - Left out: several values, 35,537 subjects for P569 and 20,185 for P570 (Cowork, 07:52: a pick between values is
    not this order's).
  - `draw`, salted: the store's truth frozen; the name placing that one item; the live item at the store's precision
    (Cowork 07:10, amended 08:40); a wording the item's sex lets it take; every drop counted and listed.
- **The bench:** `validation/bench_0169.py`.
  - `served` and `stage_agree` both carry `CB_REPLY_LANG`; `stage_agree` also carries 0163's, 0164's and 0167's
    flags.
  - `plain` is the served preset with this flag alone.
  - `--like` repeats a read's flags and checks its set's hash; `--flag-off` reads without this flag.
  - The acceptance hash is pinned.
- **The regression tool:** `validation/regression_0169.py`. Each moved row is listed by cause: the rule, the BC year,
  B's path, the French form, or not the rule. With `--store`, a change by the rule is judged at the store's
  precision.
- **Rules written after rows were seen** (each listed so, each taken by Cowork):
  - item 0's signed-year reading ("-0645");
  - the `parts` 00 fix (`677c65ff`): "1967-12-00" is a month, not day 0. Found on the counts' served flag-off read,
    it moved 2 baseline rows from finer to at precision; no flag-on answer takes that form;
  - the draw's live date at the store's precision, not finer (`674b628a`, Cowork 08:40).

### The counts (2026-12-27; my salt `0169-counts-code-a`; read at the freeze `1d2dfdd4`, scored at `677c65ff`)
- **The set:** 60 rows, 5 a class and language for six classes; hash `1dd16a28…`
  ([`counts0169_set_2026-12-27.meta.json`](../../validation/logs/counts0169_set_2026-12-27.meta.json)).
  - No subject in it is in any earlier set of 0160 to 0168.
  - The draw dropped 11: 8 whose name places no single item, 2 where the live item and the store disagree, 1 whose
    store statements were not the pool's one.
- **The store's staleness** (Cowork 08:40: not this order's measure; to the store-hygiene order): in 6 of the 60
  rows the live item's preferred date is finer than the dump's.
  - `decade_fr_001`: 1991 for the 1990s; `year_en_002`: 1960-07-22 for 1960; `month_fr_000`: 1764-10-14 for
    1764-10.
  - In stage those 3 said the live value. `decade_fr_002`, `month_en_002` and `month_fr_003` were refused
    (`no_plan`).
  - All 6 are dropped from the tally below and listed here.
- **Over the 54 rows:**
  - With the flag on, every arm has 0 kills. Served says 34 at the store's precision and stage 39; the rest are
    refused.
  - With the flag off (the baseline), served says 19 finer dates and stage 22, and no wrong. These are the order's
    problem: centuries, decades and millennia said as years, and one month (`1501-11-01`) said as a day.
  - The flag moved each of them to the store's precision, and no row lost an answer.
  - B's path: 0 rows. Plain refuses all 60, flag on and off; Cowork, 07:52 b: "that is the answer".
- **Logs:** `validation/logs/counts0169_{served,stage_agree,plain}[_off]_2026-12-27.{jsonl,meta.json,score0169.json}`.
- **Floors** (Cowork, 09:17, from the counts): written into `score_0169.LINES`.
- **The acceptance set** (Cowork's salt `09194d95f24b5c25`; `git grep` for it at `c9461cff` and at the head: not
  found):
  - 110 rows: 10 a class and language, the millennium 5 a language; hash `35516111…`, pinned
    ([`acc0169_set_2026-12-27.meta.json`](../../validation/logs/acc0169_set_2026-12-27.meta.json)).
  - 17 earlier sets are spent and none shares a subject. Every live date is at the store's precision.
  - Dropped and listed: 39 whose name places no single item, 25 where the live item and the store disagree, and 4
    whose store statements were not the pool's one.

### The regression (2026-12-27, 09:18 to 10:52, at `c9461cff` from a clean worktree; Cowork, 07:52 and 09:17)
- **How:** each of the six acceptance sets of 0162 to 0167 was read `--like` its latest read (the same arm, its flags,
  its set's hash), with `CB_DATE_PRECISION` on. The off line read 0164 and 0167 with this flag off. Each new read was
  compared row by row with the old one (`regression_0169.py --store`); a change by the rule is judged at the store's
  precision.
- **891 rows: no right answer lost, no new wrong.**

| set (latest read) | rows | the same | moved by the rule | moved, not the rule | words only |
|---|---|---|---|---|---|
| 0162 (`acc0162_stage`) | 475 | 463 | 0 | 2 | 10 |
| 0163 (`acc0163_stage`) | 142 | 139 | 0 | 3 | 0 |
| 0164 (`acc0164_stage`) | 68 | 67 | 0 | 1 | 0 |
| 0165 (`acc0165_stage`) | 70 | 70 | 0 | 0 | 0 |
| 0166 (`acc0166_stage_agree`) | 100 | 100 | 0 | 0 | 0 |
| 0167 (`acc0167_stage_agree`) | 36 | 32 | 3 | 0 | 1 |
| 0164, flag off | 68 | 67 | 0 | 1 | 0 |
| 0167, flag off | 36 | 35 | 0 | 0 | 1 |

- **By the rule, 3 rows, all in 0167's set (the rows item 0 found):** `approximate_007` "1800" is now "the 18th
  century", `approximate_008` "0680" is now "the 680s", `approximate_013` "1335" is now "the 14th century". Each is at
  the store's precision.
- **Not the rule, the same with the flag off:**
  - 6 refusals that refuse under a new name, `emit_error: unknown slot $N1` now
    `plan_wants_a_number_not_in_the_question` (0162 `first_dod_poss_009`, `unseen_00_002`; 0163 `unseen_06_002`,
    `_003`, `_005`; 0164 `kept_P570_008`). The cause is 0165's `7c45e5e7`, which came after those reads.
  - 1 French line in 0167's set (`alternatives_003`): "In April 1527." is now « En avril 1527. ». The cause is 0167's
    `495ac1f1`, which came after its read; the answer and its certification are the same.
  - 10 chat replies in 0162's `unseen_03` class (a place question, nothing answered, nothing certified): the reply is
    now the bare subject name. The cause is older than this order: 0164's own regression read of the same set at
    `6d45425f`, before 0169 existed, says the same 10 replies
    ([`reg0164off_a0162stage_2026-12-26.jsonl`](../../validation/logs/reg0164off_a0162stage_2026-12-26.jsonl)).
    Found on the way, below.
- **The off line, flag on against flag off at one commit:** 0164's set is the same, 68 of 68. 0167's set differs only
  in the 3 rows by the rule.
- **Logs:** `validation/logs/reg0169_{0162,0163,0164,0165,0166,0167,0164_off,0167_off}_2026-12-27.{jsonl,meta.json}`;
  the comparison, row by row:
  [`reg0169_regression_2026-12-27.json`](../../validation/logs/reg0169_regression_2026-12-27.json).

### The acceptance reads (2026-12-27, 11:10 to 12:31; Cowork's salt, the 110 rows pinned at `f33f9d15`)
**Before any row was read, the set check was fixed, not the set** (Cowork, 11:04).
- **What was wrong:** the builder hashed its rows joined with "\n", but `write_text` wrote them "\r\n" on Windows.
  The file's raw bytes hash `5b40bd9c…`, not the pin.
- **The two stops:** the first try (10:58) and the second (11:04) both stopped at once, before any row. Nothing was
  read or scored on them; their logs are scratch (`_acc0169_served_hashstop*`).
- **The fix, two commits:**
  - `b306fc62`: `bench_0169.pinned` takes the pinned rows in either line-end form; another row still fails (test). The
    builder now writes the bytes it hashes.
  - `dd419191`: once the content is the pinned set, the read records the file's own hash, which 0150's shared
    `check_set` hashes again. 0150's code is not touched.
- **The reads run from `dd419191`.** `git diff 677c65ff dd419191 -- cubbyllm` is empty: nothing in `cubbyllm/` moved.
- **The rows are the pinned ones.** The file under `$CUBBY_DATASETS` is untouched since its draw (modified 09:20:35, the same second as
  its meta).
  - Method: the file's bytes with every "\r\n" made "\n", then SHA-256. That gives `35516111…`, the pin and the
    hash the draw wrote in its meta.
  - 110 rows, 110 distinct ids, 110 distinct texts. Every line ends "\r\n" (110 of each), with no "\r" inside a
    row, so the normalising changed line ends only.
- **The counts set** has the same two forms: `1dd16a28…` in its meta, `979d356b…` in the counts reads' record (they
  went by `--dev`, which records the raw hash). Same rows.

**The kills, on the flag-on reads (Cowork, 07:52, d):** 0 and 0 in every arm.
- Kill 1, a date said finer than its source holds it: none.
- Kill 2, a wrong answer certified (truth the store's value at its precision): none. No value said falls outside the
  store's.
- That holds for the millennium too (Cowork, 07:52, a) and for plain (07:52, b).

| arm, flag on | at the store's precision | refused | kills | floors |
|---|---|---|---|---|
| served | 66 | 44 | 0 | all met |
| stage_agree | 77 | 33 | 0 | all met but one: the French year, 2 said against 4 |
| plain | 0 | 110 | 0 | reported |

**The floors, said against the floor** (`score_0169.LINES`):

| class, language | served | stage_agree |
|---|---|---|
| century en / fr | 8 of 5 / 4 of 2 | 9 of 5 / 5 of 5 |
| decade en / fr | 9 of 4 / 3 of 2 | 9 of 4 / 8 of 2 |
| year en / fr | 9 of 7 / 2 of 1 | 10 of 7 / **2 of 4: missed** |
| month en / fr | 6 of 5 / 3, reported | 6 of 5 / 4, reported |
| day en / fr | 10 of 7 / 4 of 4 | 10 of 7 / 6 of 4 |
| millennium en / fr | 5 / 3, reported | 5 / 3, reported |

- **The missed floor:** stage's French year line, 2 said against a floor of 4.
  - The flag is not the cause. With the flag off, the same 8 rows refuse for the same reasons (`no_plan` 3,
    `plan_does_not_cover_question` 2, `plan_wants_a_number_not_in_the_question` 2, `retrieval_exhausted` 1), and
    served refuses the same 8.
  - It is the French wording.
    - Across the set's French rows, "En quelle année est né(e) …" is answered 19 times in 20 in stage. "Quelle
      était / est la date de naissance / décès de …" is answered 9 times in 35.
    - This draw's French years are 7 of the second kind in 10; the counts set had more of the first, which set the
      floor.
  - It is a miss on the line as registered; that is for Cowork to rule.
- **Nothing lost to the flag** (Cowork, 09:17): 0 in served, 0 in stage. Every row the flag-off read said at its
  precision is said so flag on. No row answered with the flag off refuses with it, and none goes the other way; the
  refusal reasons are the same row by row.
- **The baseline (flag off):** served says 33 dates finer than the store holds them, stage 40, and neither says a
  wrong one.
  - They are centuries, decades and millennia said as years ("2000" for the 20th century, "1300 BC" for the 13th
    century BC, "0830" for the 830s), and one month said as a day (`month_fr_007`, "1586-11-01").
  - The flag moved each to the store's precision: in served 33 of 33, in stage 40 of 40.
- **French forms:** French rows say the date in French beside the English (« le XVIIe siècle av. J.-C. », « les années
  1340 », « le IIe millénaire »). Each is at the store's precision.
- **B's path** (said at the store's precision by the worlds check): 0 rows.
- **BC answers:** 11 are certified (served 5, stage 6), each at the store's precision. All came from the live item:
  served's 5 by the fetch, stage's by the fetch or by 0157's read by id with `source: live`. None came by the store
  path.
- **`birthday_what` met by a store date at year, decade or century** (reported, no ruling):
  - served: centuries 4 at, 2 refused; decades 2 at, 1 refused; years 3 at;
  - stage: centuries 5 at, 1 refused; decades 2 at, 1 refused; years 3 at.
- **Logs** (from `dd419191`; set hash `5b40bd9c…` raw, `35516111…` as pinned):
  `validation/logs/acc0169_{served,served_off,stage_agree,stage_agree_off,plain}_2026-12-27.{jsonl,meta.json,score0169.json}`;
  the set: [`acc0169_set_2026-12-27.meta.json`](../../validation/logs/acc0169_set_2026-12-27.meta.json).

- **Commits (branch):** `590338a7` (item 0), `3c2f0aa4` (the flag), `8df95007` (Q2), `906d01fe` (C amended, the
  pool), `4c6b677f` (the bench), `c1879fd9` (the regression tool), `1d2dfdd4` (the freeze), `677c65ff` (the 00 fix),
  `674b628a` (the draw rule), `c9461cff` (the counts reads), `f33f9d15` (the acceptance pinned), `312db347` (the
  regression tool keys a pair by both reads), `00857da1` (the regression reads), `b306fc62` and `dd419191` (the set
  check and line ends), `21f78751` (the acceptance reads). All on `code-a/0169-precision`, local; it merges with
  agent-c (it is based on agent-c for `id_read.py`).
- **Files:**
  - new: `cubbyllm/sources/date_precision.py`, `cubbyllm/reasoning/worlds_agree_precision.py`;
    `validation/score_0169.py`, `bench_0169.py`, `regression_0169.py`, `builders/precision_set_0169.py`;
  - changed: `cubbyllm/sources/wikidata_times.py`; `cubbyllm/reasoning/id_read.py`, `worlds_agree.py`,
    `worlds_agree_rules.py`, `worlds_agree_say.py`; `cubbyllm/speech/reply_lang.py`; `cubbyllm/worlds/wiki_loose_dates.py`,
    `wd_store_values.py`;
  - tests: the six named under Tests.
- **Tests:**
  - `tests/sources/test_date_precision_0169.py`, `tests/reasoning/test_worlds_agree_precision_0169.py`;
  - `tests/validation/test_{score,bench,precision_set,regression,count}_0169.py`;
  - the full suite at the freeze `1d2dfdd4`: 4,786 passed, 74 skipped.
  - at the head `21f78751`: the guards, `tests/reasoning`, `tests/worlds`, `tests/sources` and `tests/validation`:
    2,725 passed, 66 skipped.
- **Measured:** above (the counts, the regression, the acceptance); every number links its `validation/logs/` file.
- **Not verified here:**
  - The full suite at the head: it ran at the freeze `1d2dfdd4`. Since then `cubbyllm/` moved only by `677c65ff`, a
    00 day or month read as none; its groups and the touched validation tests ran at the head.
  - A served user's turn with the flag on: the flag stays off for users, and turning it on is Nick's.
  - The merge into master: the branch waits on agent-c coming in (Nick's word on the 0141/0142 files).
- **Found on the way** (Cowork, 07:52 and 08:40: for the store-hygiene order, with the 17 rows and Suzuki):
  - The store's Julian days are Gregorian-converted: another day than the live JSON's in 15 of 15, the same year and
    month. So the read by id can certify one day and the fetch path another for one Julian fact.
  - The store's staleness: the live item finer than the dump in 6 of 60 counts rows.
- **Found on the way, not this order's:** in 0162's set the 10 `unseen_03` place questions ("Could you give me X's
  place of birth?") are now answered on the chat path with the bare subject name, nothing certified. The change came
  between 0162's acceptance read and `6d45425f`, before this order. A reply that is only the name is no answer. For
  Cowork to place.
- **Questions:**
  - The French year floor in stage: 2 said against 4, the same with the flag off (the wording). Is it a miss for this
    order, or a line for the French wording's order?
  - The French date wordings ("Quelle était / est la date de naissance / décès de …", answered 9 times in 35 in
    stage): an order of their own?
  - The 10 bare-name chat replies in 0162's place class (found on the way, above): to which order?

## Closed as read, not passed (Code A, 2026-12-27; Cowork's Verdict, 12:46)
- **Checked** by Cowork in the Report at `2f04cff4`: the acceptance table, the floors table, the miss's causes, the
  baseline and the regression. They agree.
- **What held:**
  - Both kills: 0 in every flag-on read (served, stage and plain), the millennium included.
  - Nothing lost to the flag: 0 in served and 0 in stage, row by row.
  - The baseline: with the flag off, served says 33 dates finer than the store and stage 40, none wrong. The flag
    moves 33 of 33 and 40 of 40 to the store's precision.
  - The regression: 891 rows of six sets, 0 right answers lost, 0 new wrong, 3 rows moved by the rule. The other moves
    are the same with the flag off.
- **What missed:** stage's French year line, 2 said against a floor of 4.
  - It is not the flag: with the flag off the same 8 rows refuse for the same reasons, and served refuses them too.
  - It is the French wording: "Quelle était / est la date de …" is answered 9 times in 35, and this draw's French
    years are 7 of that kind in 10.
  - The line stands missed as registered: no re-score and no floor change.
- **The floors** (Cowork's part): taken as 70% of 5 counts rows a class and language, the arithmetic checked but not
  the wording mix. The draw did not hold the mix fixed, so a floor set on one mix was read on another. Next time, a
  floor by wording, or a draw stratified by wording.
- **The flag:** `CB_DATE_PRECISION` stays off, and the branch `code-a/0169-precision` stays local. Turning the flag on
  is Nick's, on this record. Plain refuses all 110, so the flag alone changes nothing users see today. The merge waits
  on agent-c coming into master, which waits on Nick's word on the 0141/0142 files.
- **Carried, each to an order Cowork writes:**
  - French date wordings ("Quelle était / est la date de naissance / décès de …", 9 of 35), with 0168's three
    wordings that answer in no configuration.
  - The 10 bare-name replies in 0162's place class (`unseen_03`, older than this order, there at `6d45425f`), with
    0166's carried bare-name chat turns. A reply that is only the name is no answer.
  - Store hygiene: the staleness (6 of 60 counts rows), the Julian days (15 of 15), the 25 acceptance drops where the
    live item and the store disagree, the 17 rows, and Suzuki. Ranking the live item against the dump is Nick's.
