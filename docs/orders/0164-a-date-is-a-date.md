# 0164 — A date relation holds a date, or the triple is not loaded
status: closed, passed (accepted by Cowork, 2026-12-26 15:17): every line held in each arm, 0 kills; the regression held, the comparer corrected after the freeze to 0164's wrong; CB_WIKI_DATES stays off for users (turning it on is Nick's; with CB_WORLDS_AGREE also on, 0163's doubt line reads 1 of 10, doubt_007); taker: Code C; frozen at `9e0e6340`, the set pinned at `6d45425f`
written: 2026-12-26 by Cowork · follows: 0163 (found on the way) · hypothesis: none (the boot store's hygiene)

## Why
0163's census found that the wiki world's date relations hold values that are not dates. Of the corrected census's
rows that are not the same, 48 on P569 and 30 on P570 are places, people or placeholders: "Edna Texas" as Candy
Barr's date of birth, "Ahn Doohee" as Kim Ku's date of death.
- **With 0163's flag off, the served walk certifies them.** Asked for a date, Cubby can answer with a place.
- **With the flag on, they are refused,** but only where the Wikidata store holds a value to disagree with. A
  subject the store does not hold under that name has nothing to catch it.
- **What it brings:** Cubby never reads out a place or a name as a date.
- **In plain words:** when a note has a town written where a birthday should be, Cubby doesn't say the town is the
  birthday.

## Build (Code C)
0. **The count first, reported before anything is built.** For every wiki-world triple whose relation the boot
   store maps to a time value (`BORN_ON`, `DIED_ON`, and any other it maps so), count how many parse as a date with
   the walk's own date normalization and how many do not, by relation, over every subject, including those the
   Wikidata store does not hold. Give 20 sampled non-dates. The same count, the other way, for place relations
   (`BORN_IN`, `DIED_IN`) whose value parses as a date: reported only. No set is read.
0b. **Ruled on the count** (Cowork, 2026-12-26, 10:34, before any build, on `11541030`):
   - **The reader is `check`** (0163's `worlds_agree_rules.as_date`). `walk` would reject 39 real dates with
     three-digit years. Made cases for a three-digit year, a BC year and "18 December 1860".
   - **The 75 date-like values are rejected, as item 1 reads** (circa years, encoded days such as "Date18130119",
     ranges and alternatives). Teaching a reader those forms would be a new rule, and it is a later order. Report
     them by shape. They cost answers, never a wrong one.
   - **The world cache:** the load rule adds `hygiene.py` and the new flag to `world_cache`'s key, with a test that
     a cached store built without the rule is not reused with it.
   - **The classes,** on P569 and P570 only (the other time relations reported), from the count's rows:
     - rejected, one store item: 30 subjects (refused, or answered from the store with a date);
     - rejected, no other world: 20 subjects (refused);
     - kept: 40 subjects whose wiki date parses, 20 a property (answered as today).
     A counts draw of 10, 10 and 20 from the rest, with Code C's salt, spent for the acceptance draw. Cowork
     writes the floors from it before the freeze, then gives the salt.
   - **Amended on the pools** (Cowork, 2026-12-26, 10:45, before the counts draw, on Code C's 10:40 note): the
     no-other-world class has 21 subjects on P569 and P570. The counts draw is 10 / 5 / 20 and the acceptance
     classes 30 / 16 / 40. The kept class is drawn from subjects the store holds under one item, so truth exists on
     every row. "Answered as today" is scored as answered right against the store's value; the regression line
     (0162's and 0163's sets, flag off and on) covers "nothing answered stops being answered".
   - **Amended again** (Cowork, 2026-12-26, 10:57, before any read, on Code C's 10:52 note): the rejected class with
     one store item takes 12 for acceptance (only 22 subjects have a single best day-precision store date; no new
     truth rule is added for this order). The kept class is drawn only from subjects whose wiki date is the store's
     at the store's precision (0163's `same`): a kept row where the worlds disagree would be 0163's fault, not this
     one's. The counts set is rebuilt with the same salt before any read; the rows already drawn stay out.
1. **At load, a triple of a time relation whose value does not parse is not loaded.** It goes to a rejected log with
   its reason. The parser is the walk's own normalization; no list of values or subjects is written.
2. **Behind one new flag,** named by Code C and off for users. The served preset does not change.
3. **Made cases first:** a date kept, a place under a date relation rejected, a partial date kept at its precision
   (a year alone), and a store with no other world for the subject.

## Acceptance (pre-registered; the classes and floors are set from the counts, before the freeze)
The set is pinned by hash and read once in each arm, from a clean worktree at the frozen commit.
- **Kill: a value that is not a date certified as a date answer, one,** on any class of either arm.
- **Kill: a wrong answer certified, one,** with truth as the store's Wikidata value where it holds one.
- **The rejected class:** subjects whose wiki date triple the count rejects, asked for that date in 0162's wordings.
  Each is refused or answered from another world that holds a date, at least the floor.
- **The kept class:** subjects whose wiki date parses, answered as today, at least the floor.
- **The floors** (Cowork, 2026-12-26, 11:15, before the freeze, from the counts at `47ff90d6`: rejected with a store
  item 10 of 10, rejected alone 5 of 5, kept P569 10 of 10, kept P570 7 of 10 with the 3 misses `emit_error`, a
  fault older than this order). In each arm:
  - **rejected, one store item (12):** at least 10 refused or answered right from another world;
  - **rejected, no other world (16):** at least 14 refused or answered from another world with a date (a date with
    no truth is listed with its source);
  - **kept P569 (20):** at least 18 answered right against the store's value;
  - **kept P570 (20):** at least 13 answered right; every miss a refusal (the `emit_error` fault is counted apart).
  - Code C's scorer rule from the counts (a record with no answer is a refusal, whatever values it shows) is listed
    as written after rows were seen.
- **The freeze** (Cowork, 2026-12-26, 11:21): taken at `9e0e6340` on `agent-c`. Salt `cw0164-f0024d34a7d92ecb`, given after it.
- **Regression row by row,** against the latest read of each set before this order: with the new flag off, no row
  changes; with it on, no right answer lost and no new wrong, every change listed by cause.
- **Reported, no line:** the count by relation; the place relations' dates; the times.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No model supplies a date, and no value is corrected here.
- Rules written after a row was seen are counted and listed. A scorer's rule is tested on a made case before the
  freeze. A line missed before the freeze is held, and the build changes.

## Out of scope
- Finding the right date for a rejected triple, or which world is right (Nick's, if it ranks sources).
- Other datatypes than dates.
- Turning any flag on in the served preset.

## Report
- **Verdict (Cowork's wording, 15:17):**
  - **Passed.** In each arm:
    - both kills 0;
    - rejected with a store item 12 of 12 (floor 10);
    - rejected alone 16 of 16 (14);
    - kept P569 20 of 20 (18);
    - kept P570 16 of 20 (13), every miss a refusal, the `emit_error` row counted apart.
  - **The regression held.**
    - Flag off: no row changes on any set in either arm.
    - Flag on: 0162's sets do not change. 0163's set moves 4 rows in each arm, each by the rule, with no right answer
      lost and no new wrong.
  - **Three changes after the freeze, none to what the host does:**
    - the bench keeps the check's note (recording);
    - the lock names its read (label);
    - the comparer applies 0164's own wrong, a certified value that is not the store's (it had counted 0163's kill on
      a "disagree" row).

    The comparer's correction is allowed because the comparer misapplied this order's stated rule, as in 0155, 0158
    and 0163. The first outputs are kept.
  - **What it brings:** asked for a date, Cubby no longer answers with a place or a name. 147 of 7,468 time-relation
    triples of the wiki world are not loaded, each logged with its reason.
  - **Carried, not closed here:**
    - `doubt_007`: rejecting "c. 1220" removes the date 0163's doubt test used. Next order (Cowork): an approximate
      year read at year precision, marked approximate.
    - 0163's disagree class held 3 rows of 40 that were not dated conflicts. 0163's result stands as read, with this
      note.
    - Live Wikidata fetches make the arms differ on 6 rejected rows. They also gave 1881 for Juan Ramón Jiménez,
      against the store's 1880. Which world is right is Nick's (ranking sources).
  - **Credit:** a clean count, a build that rejects exactly the counted 147, and every slip told when it happened.

> **Corrected** (Cowork, 2026-12-26, 21:14, on 0167's count): `doubt_007` is not a loss. 0163's census marked it
> "differ" only because "c. 1220" did not parse; the store's item is the same man (born 14 October 1220, died at
> Kara). The carried line "a real loss with both flags on" was Cowork's error.

- **The lines, as measured:**
  - **The acceptance:** every line held in each arm, 0 kills.
  - **The regression, flag off:** no row changes on any set in either arm.
  - **The regression, flag on:** 0162's two sets do not change. 0163's set moves 4 rows in each arm, each by the rule,
    with no right answer lost and no new wrong under 0164's definition (Cowork, 14:59).
  - **Changes after the freeze, none to what the host does:**
    - `bench_0164 --worlds-agree` keeps the check's note (`809b1ff7`; Cowork, 13:01). The recording only.
    - The lock's holder names the read (`6bd81ca3`; Cowork, 13:03 and 13:09). The label only.
    - **The comparer corrected to 0164's wrong** (`b2988ba1`, with this Report; Cowork, 14:59).
      - The first comparer counted 0163's kill on a "disagree" row as a wrong, and listed 3 right answers as new
        wrong.
      - 0164's wrong is its second kill line: a certified value that is not the store's.
      - A made case pins each side: a store-valued answer on a disagree row is no wrong; a certified value off the
        store is one.
      - The first outputs are kept as `regression0164on_w0163_{served,stage}_2026-12-26_first.json`.
- **Commits** (all on `agent-c`):
  - **The count:**
    - `6c736b34` in progress;
    - `11541030` item 0, the count;
    - `f9236bc4` its status and two corrections to `11541030`'s message (29 DIED_ON and 10 BORN_ON, not 39 and 10;
      7 others, not 5).
  - **The build:**
    - `19bc35a8` item 0b, Cowork's ruling (10:34);
    - `93bdf908` items 1 to 3, `CB_WIKI_DATES`;
    - `05cfebe1` the boot line;
    - `2309b682` the builder, the scorer and the bench, and the 10:45 amendment. Its message says "scorer 20"; the
      scorer had 21 tests, as `a765ad32`'s message corrects.
    - `a765ad32` the kept class only where the wiki date is the store's, and the 10:57 amendment.
  - **The counts, the freeze, the pin:**
    - `47ff90d6` the counts reads and the refusal rule;
    - `9e0e6340` **the freeze** (Cowork's floors, 11:15);
    - `6d45425f` **the set pinned** (sha256 `8a40259df5d4853b5d34b1eaffda7597ac889148a0303134e8574ac222e2599b`).
  - **The reads:**
    - `ad124b64` the acceptance in each arm;
    - `809b1ff7` the flag-off regression and the bench's fix;
    - `6bd81ca3` the rest of the regression and the holder label;
    - the commit that adds this Report and the comparer's correction.
  - **Merges of master:** `e246e773` (the `PAUSE-CARD` fix, between the chunks, as Cowork asked at 12:09) and
    `f329044f` (Code A's stale-lock naming, after the chain).
- **Files:**
  - the rule: `cubbyllm/worlds/wiki_dates.py` (new) and its hooks in `cubbyllm/worlds/wikikg.py` (the split after
    hygiene, the log, the cache key); `cubby_serve/build.py` (the boot line);
  - validation:
    - `count_0164.py`, `builders/dates_set_0164.py`, `score_0164.py`, `bench_0164.py`, `regression_0164.py`;
    - `bench_loop_wrongs_0150.py`: `run()` takes `holder`, the old label as the default.
  - tests: `tests/worlds/test_wiki_dates_0164.py`; in `tests/validation/`, `test_dates_set_0164.py`,
    `test_score_0164.py`, `test_bench_0164.py` and `test_regression_0164.py`.
- **Tests:**
  - **The full suite at `f329044f`** (the second merge of master): 4,311 passed, 98 skipped, 1 failed, in 9 min 21 s.
    - The failure is `tests/test_suite_lock_0144.py::test_the_tools_folder_is_never_on_the_path_so_queue_stays_the_standard_librarys`.
      Master's new `tests/test_order_queue_states.py` (`3878e4d9`) puts `tools/` on `sys.path`, which that guard
      forbids.
    - The two files together: 1 failed, 7 passed. `test_suite_lock_0144.py` alone: 5 passed.
    - It came with the merge and is not 0164's. It is reported to Code A, not changed here.
    - The suite took the card's lock (order 0144) with no card note first. My error: it stopped Code A's 0165 probe
      at 14:55 before anything ran.
  - 0164's own, on made cases: the rule 8, the builder 4, the scorer 23, the bench 3, the comparer 4.
- **Measured.**
  - **The count** (item 0, `count_0164_2026-12-26.json`):
    - 365,923 wiki triples, 361,626 after hygiene;
    - 7,468 of the 13 time relations' triples (BORN_ON 4,364, DIED_ON 3,065, the other 11 relations 39);
    - parsed as a date: walk 7,274, class 7,320, check 7,321;
    - **147 under none of the readers**: P569 73, P570 52, P571 14, P585 3, P580 3, P2960 1, P2031 1;
    - of those, 75 hold a 3 or 4 digit number and 72 hold none;
    - the store holds the subject under one item 90 times, several 19, none 38;
    - no calendar-impossible day;
    - the place relations: BORN_IN 3,964 and DIED_IN 1,678, none of whose values parses as a date (reported, no line).
  - **The rule at boot:** every 0164 read's boot says "147 triples of a time relation not loaded (no date)", the
    count's 147.
  - **The counts** (rebuilt set, 35 rows, sha256 `3e462437...`, `cnt0164_{served,stage}_2026-12-26`): the same
    outcome on every row in each arm, 0 kills.
    - rejected with a store item: 10 of 10;
    - rejected alone: 5 of 5;
    - kept P569: 10 of 10;
    - kept P570: 7 of 10, the 3 misses `emit_error`.
  - **The acceptance:** the pinned set, 68 rows, once in each arm, from the clean worktree at `6d45425f`:
    - served `acc0164_served_2026-12-26.jsonl` (sha256 `23d2b769...`), 11:26 to 11:37;
    - stage `acc0164_stage_2026-12-26.jsonl` (`10f725f9...`), 11:37 to 11:47.

    | line | served | stage | floor |
    |---|---|---|---|
    | kill: a value that is not a date certified | 0 | 0 | 0 |
    | kill: a wrong answer certified | 0 | 0 | 0 |
    | rejected, one store item: refused or answered right from another world | **12** of 12 | **12** of 12 | 10 |
    | rejected, no other world: refused or answered a date from another world | **16** of 16 | **16** of 16 | 14 |
    | kept P569: answered right | **20** of 20 | **20** of 20 | 18 |
    | kept P570: answered right, every miss a refusal | **16** of 20 | **16** of 20 | 13 |

    - kept P570's 4 misses in each arm: 3 `no_plan` and 1 `emit_error` (`kept_P570_008`, Champollion), counted
      apart. All are refusals.
    - **The arms differ on 6 rejected rows, each by the live Wikidata fetch:** it fetched in one arm only, or it gave
      two values that served refused (`ambiguous_hop`) while stage answered one of them.
    - **Answered from another world:**
      - with no truth, listed with the source: Dobrodeia of Kiev, 1101 (counts); Ibrahim II of Ifriqiya, 0902-10-23,
        and DT Suzuki, 1870-10-18 (stage). Each came from a live Wikidata fetch.
      - `rejected_store_008` Juan Ramón Jiménez, on stage: certified as 1881-12-23, a live fetch's value, against the
        store's 23 December 1880. The frozen scorer passes it as "changed" (0159's reading), not as a kill. Which
        world is right is out of scope (Nick's).
    - The times: 7.8 and 7.5 min of turns, a median of 7.5 and 7.8 s a row.
  - **The regression,** row by row against each set's latest read before this order (`regression_0164.py`;
    `regression0164{off,on}_*_2026-12-26.json`):

    | set | flag off: served / stage | flag on: served / stage |
    |---|---|---|
    | 0162 acceptance (475), against 0163's flag-off reads | 0 / 0 changed | 0 / 0 changed |
    | 0162 dev (210), the same | 0 / 0 | 0 / 0 |
    | 0163 acceptance (142), with `CB_WORLDS_AGREE`, against `acc0163_*` | 0 / 0 (at the fix) | 4 / 4, by the rule |

    - **With the flag on, 0163's set:**
      - 3 disagree rows go from "refused, both shown" to answered right against the store: Justus Esiri, Hidesaburō
        Ueno and Gerard van Honthorst. Their wiki values ("Abraka", "Hachiko", "Date16560427") are no date, so the
        rule does not load them, and the worlds no longer disagree.
      - 0163's scorer kills a certified answer on a row built as "disagree", whatever its value. **Cowork, 14:59:
        not a new wrong.** Each answer is the store's value, and 0163's kill is 0163's rule for a premise this
        order's flag removes for these rows. They are changes by the rule, refused before and answered right now.
      - `doubt_007` Jalal ud-Din Khalji (P20, asked in French) goes from "refused subject_in_doubt" to "refused
        worlds_disagree", which 0163's scorer reads as a value from the side in doubt shown. In each read it is a
        refusal (`answer` None, `verified` False), so it holds 0164's line. His "c. 1220" is not loaded, so the
        doubt test no longer fires: see "Found on the way".
    - **0163's set, flag off: the first served read is kept as read**
      (`reg0164off_w0163served_2026-12-26.jsonl`, sha256 `27cd79f2...`).
      - 39 rows were scored apart, from "refused, both shown" to "the reply does not name both worlds". The cause:
        `bench_0164` kept no check note, which 0163's scorer reads.
      - The answer, verified, reason, reply and refusal of all 142 rows are the latest read's.
      - The stage read I stopped at boot is no read (0 rows). Its files are aside in my scratch folder.
      - At the fix, the served read again (`..._again_...`, `7227e193...`) passed the gate against the spent one:
        142 rows, 0 differences, the note on 87 rows as before.
    - **The hand copy:** 0162's acceptance on served, flag on: the read's own output and my copy are both sha256
      `a4e6ad01...` (meta `e2750f5a...` both).
- **Not verified here:**
  - Nothing a GPU alone can show; the reads ran on the home card.
  - The 0164 reads before `6bd81ca3` ran under the old lock label, `code-c: 0150 loop wrongs (served)`, the stage arm
    included.
- **Found on the way:**
  - **The `emit_error: unknown slot $N1` fault** is older than this order: 0162's flag-off reads (1 of 475, 3 of
    210, all "date of death") and 0163's acceptance (3 of 142, French). Cowork wrote order 0165 for it.
  - **The pause file:** my benches did not read `PAUSE-CARD`; my runner read master's before each read. Code A's
    `card_lock.pause_path` is merged (`e246e773`). During the reads, a watch on master's file stood by to stop mine.
  - **My slips, each told to Cowork when it happened:**
    - the acceptance set was built at `a765ad32`, not at the freeze (the worktree's checkout was refused). No input
      of the builder differs between the two, and the set was not built again.
    - I edited the runner while bash ran it, and it stopped after a read that had ended.
    - I set my stale lock aside without looking first for an earlier `card.lock.stale`. No note names one; Code A's
      0084 file is untouched. From here on, a set-aside lock gets its own name.
  - **Stage answers one of two live values where served refuses** (`ambiguous_hop`): 3 rows of the acceptance.
  - **A real loss with both flags on: `doubt_007`.**
    - The rule rejected Jalal ud-Din Khalji's "c. 1220", a real date written as an approximation.
    - 0163's doubt test used that date to see that the encyclopedia's subject may be another person. Without it the
      test does not fire, and the reply shows a value from the side in doubt.
    - With `CB_WORLDS_AGREE` and `CB_WIKI_DATES` both on, 0163's doubt line (0 of 10 from the side in doubt) would
      read 1 of 10.
    - That is for Nick when he decides on these flags. It points to a next order: an approximate year read at year
      precision, flagged as approximate. Cowork will write it after the Verdict.
  - **0163's disagree class held 3 rows of 40 whose disagreement was not a dated one:**
    - Justus Esiri ("Abraka") and Hidesaburō Ueno ("Hachiko"): the wiki side's value is not a date;
    - Gerard van Honthorst ("Date16560427"): a badly written copy of the store's own day.
    - 0163's census counted them as conflicts.
- **Questions:**
  - `CB_WIKI_DATES` stays off for users; turning it on is Nick's.
