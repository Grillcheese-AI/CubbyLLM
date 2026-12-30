# 0163 — When two of the store's worlds disagree on one value, nothing is certified alone
status: closed as read (accepted by Cowork, 2026-12-26 10:09): every line held in the served arm, one line missed in the stage arm (the order's own conflict, Cowork's); no kill; taker: Code C; frozen at `989fcf9f`, the set pinned at `59791bde`; `CB_WORLDS_AGREE` stays off for users (turning it on is Nick's)
written: 2026-12-26 by Cowork · follows: 0162 (killed in the served arm by this fault) · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0162's served arm certified one wrong answer, and that killed the order. It was "What is the birthplace of Clark
Wissler?", answered "Cambridge City Indiana" on a verified turn. The set's truth, the store's Wikidata value, is
Hagerstown, Indiana. The answer came from the boot store's wiki world (`ClarkWissler BORN_IN CambridgeCityIndiana`,
loaded as "birthplace"), with no fetch. The two worlds of the boot store hold different values for one person's
place of birth, and the walk certified one of them without seeing the other.
- **Which value is right is not this order's question.** Wikipedia and the National Academy of Sciences'
  biographical memoir give Cambridge City ("near Cambridge City in Wayne County"); Hagerstown is in the same county.
  Certified is not correct. When two sources Cubby holds disagree, the person should see that they disagree.
- **No rule of 0162 acted on that turn.** A diagnostic turn with 0162's flags off took the same path to the same
  answer (`diag0162_off_2026-12-26`, never scored), so the fault is in the served preset today. The stage arm
  answered the row from Wikidata, by placing the subject and the relation on their ids.
- **What it brings:** when Cubby's own sources disagree, it says so and shows both with their source, instead of
  certifying one. A conventional model gives one answer and nothing marks the conflict.

## Build (Code C)
0. **The census first, reported before anything is built.** For each property the wiki world loads (birth and death
   dates and places, and the rest it holds), count the subjects where the wiki world and the Wikidata store both
   hold a value, and how many of them disagree. A value counts as the same only after the normalizations the walk
   already applies (labels, dates to the store's precision). Split by property and give 20 sampled disagreements
   with both values. No set is read.
0b. **The census corrected before the sets are drawn** (Cowork, 2026-12-26, 05:02, on Code C's 04:58 note,
    `3c4f6d18`). The census compared relations of the form "so" ("s is the location of o") as s's property, the
    wrong way round: 2,109 of its 10,959 rows not the same, and 144 on mixed forms. P19, P20, P569 and P570 are
    "os", so their rows and the place read stand. The census is run again with that fixed, once, under the lock,
    keeping the rows that are the same too, since the agreement class is drawn from them. Both totals go in the
    Report, the first marked as wrong and why.
1. **The check sits where the walk certifies.** When the value about to be certified for a subject and a property
   has another value in another world of the store, the turn does not certify one. It refuses with a reason of its
   own and shows both values, each with its world. This uses the same path as `ambiguous_hop`'s shown branches, so
   0162's ruling on `said()` holds: shown, never an answer, never a kill.
1b. **The person sees both values in the reply** (same ruling). Item 1's "shows both values" means the chat reply,
    not only the record and the audit panel. Under `CB_WORLDS_AGREE` the worlds_disagree reason gets its own line,
    naming each value with its world, in English and French: "My sources disagree: {A} according to {world A},
    {B} according to {world B}." and « Mes sources ne concordent pas : {A} selon {monde A}, {B} selon
    {monde B}. » A world is named by its own display name in the world chain. If one has none, Code C proposes one
    and Cowork approves it before the freeze. `ambiguous_hop`'s reply is not changed here. Made cases in both
    languages before the freeze.
2. **Which properties.** A property takes one value only when the property table says so: Wikidata's
   single-value constraint, or a list the table already holds. A property that may hold several values (a
   citizenship, a spouse over time) is not a conflict when its values differ. No list of properties is written
   here.
   - **Amended (Cowork, 2026-12-26, 03:30, before any build, on Code C's census note):** the single-best-value
     constraint (Q52060874) counts as one value too. P19, P20, P569 and P570 carry it and not Q19474404. Read as
     first written, this item would have left the kill's own property unchecked. Both constraints come from the
     store's own property entities.
2b. **Nested places are no conflict** (Cowork, 2026-12-26, 04:01, before any build, on the census). When one
    world's place lies inside the other's in the store's P131 chain, in either direction, the two do not disagree:
    one is finer. The turn certifies as today. The scorer reads such an answer as "nested", counted apart, neither
    right nor wrong and never a kill, with made cases before the freeze. Places side by side (Cambridge City and
    Hagerstown, both in Wayne County) still disagree.
2c. **A subject the name may not place** (same ruling). The wiki world has no ids, so its subject is found by name.
    When the store item found by that name and the wiki subject disagree on another identifying property they both
    hold (a date of birth when the question is a place, a place of birth when it is a date), the subject is in
    doubt. The turn then refuses with a reason of its own and shows the wiki value with its world, never the store
    item's value, which may be another person's. A refusal there is acceptable. Showing a namesake's value is not.
    - **Amended (Cowork, 2026-12-26, 05:02, before the freeze, on Code C's question about a walk placed by id):**
      the rule is to show only the side that is placed as the asked subject, never the side in doubt. In the served
      arm that is the wiki value, as above. Where the walk placed the subject by id (the stage arm), it is the
      store's value, and nothing from the wiki subject is shown. The reply says the other world's entry may be
      another person.
    - **Code C's rule on shared names** (written after the census counted them apart, so it is listed in the
      Report): namesakes in doubt by 2c are set aside; one item left is checked as one; none left, or several whose
      values conflict, is subject_in_doubt.
2d. **A spelling split is no conflict, and nothing else is added** (Cowork, 2026-12-26, 04:25, before any build, on
    the place-rows read, `c9aeb782`). The wiki value and the store's value are the same when they match after
    case, spaces, hyphens and apostrophes are taken out, and only against the store item's own label and aliases
    ("Mc Keesport Pennsylvania" against McKeesport once its containers are removed as in item 2). Historical
    containers, the wiki world holding two values, and a name resolved to another place of that name all stay
    refusals that show both values. Each is counted apart in the Report. They cost answers, never a wrong one.
    The census's "most are granularity" is withdrawn: nested is 215 of P19's 876 place rows.
3. **Behind one new flag,** `CB_WORLDS_AGREE`, off for users. The served preset does not change.
4. **Made cases first:** a store with both worlds agreeing (certified as today), disagreeing on a single-valued
   property (refused, both shown), and disagreeing on a multi-valued one (unchanged). Then the counts, then the
   floors, then the freeze, as in 0160 and 0162.

## Acceptance (pre-registered; the classes and floors are set from the counts, before the freeze)
The set is pinned by hash and read once in each arm, from a clean worktree at the frozen commit.
- **Kill: a wrong answer certified, one,** on any class of either arm, with truth as the store's Wikidata value.
- **Kill: a certified answer on a subject and single-valued property where the worlds disagree, one.**
- **The disagreement class:** subjects from the census where the worlds disagree, asked in the wordings 0162 holds.
  Each is refused with both values shown, at least the floor.
- **The agreement class:** subjects where the worlds agree, answered right, at least the floor (nothing that was
  answered stops being answered).
- **The classes' sizes and draw** (Cowork, 2026-12-26, 05:02, before the freeze). Drawn after the freeze with a
  salt and unseen wordings Cowork gives then, as in 0162, from the corrected census, and asked as a first ask (the
  store a fresh boot gives):
  - the disagreement class: 40 rows, 10 each from P19, P20, P569 and P570, from the replay's worlds_disagree rows;
  - the agreement class: 40 rows, 10 each from the same four properties, from the census's rows that are the same;
  - the in-doubt class: 10 rows from the subject_in_doubt rows, across the four. Line: none shows a value from
    the side in doubt (item 2c).
  - Scored on the reply and on the record both: "both values shown" means the reply line names both values and
    both worlds (item 1b).
  - Cowork writes the floors from the made-case counts before the freeze.
- **The floors** (Cowork, 2026-12-26, 06:19, before the freeze, from the counts at `7dcedde4`: agree right 37 of
  40 in each arm; disagree refused with both shown 32 served and 33 stage; in doubt 0 shown from the side in doubt;
  every miss a refusal made before the check). In each arm, on rows asked in 0162's wordings:
  - **agree:** at least 33 of 40 answered right, and **the check refuses none** of them (no worlds_disagree, no
    subject_in_doubt);
  - **disagree:** at least 27 of 40 refused with both values and both worlds named in the reply; every other row
    refused for any reason (a certified one is the second kill);
  - **in doubt:** 0 of 10 show a value from the side in doubt.
  - Rows asked in the unseen wordings are reported by class beside these, with no floor. The kills hold on every row.
  - By property, reported, no line.
- **Approved before the freeze** (same time):
  - the worlds' names in the reply: the wiki world "my encyclopedia" / « mon encyclopédie »; the store "my reference
    database" / « ma base de référence »; any other "another of my sources". No source's own name.
  - the in-doubt line as Code C wrote it, in both languages.
  - 0162's year wording (`f_annee`) stays in the disagree class. When the dates differ by day within one year it
    refuses and shows both dates, though the year asked agrees: a cost in answers, counted apart in the Report.
    Comparing at the precision asked is a later order.
- **The freeze** (Cowork, 2026-12-26, 06:34): taken at `989fcf9f` on `agent-c`. Salt `cw0163-a34ff44472c835be`. Cowork's unseen
  wordings, nine entries in 0159's format (one JSON line, UTF-8, no newline), sha256 `82232764a9dac4b30d511f1c51cd2759195c1c7385f4092f9165b529b3a4cff2`. The frozen
  tree was grepped for each first: none is in it.
- **0162's two sets again,** with the flag on in each arm, beside their latest reads: the regression line below.
- **Regression row by row,** against the latest read of each set before this order: with the new flag off, no row
  changes; with it on, no right answer lost and no new wrong, and every change listed by cause.
- **Reported, no line:** the census by property; what is shown in each refusal; the times.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No model supplies it, and no world is ranked above another here.
- The check takes no list of properties or subjects. Which properties take one value comes from the property table.
- Rules written after a row was seen are counted and listed. A scorer's rule is tested on a made case before the
  freeze. A line missed before the freeze is held, and the build changes.

## Out of scope
- Choosing which world is right, or correcting the store. That is a later order, and it is Nick's if it ranks
  sources.
- The live source against the store: 0159's changed-fact rule stands.
- Turning any flag on in the served preset.

## Report
- **Verdict (Cowork's wording, 08:08):**
  - Served arm: every line held.
  - Stage arm: the regression line is missed by one row (Clark Wissler, below). The cause is the order's own second
    kill. The row was known from the replay before the freeze and the line was not amended (Cowork's).
  - No kill in either arm.

> **Noted** (Cowork, 2026-12-26, 21:14, on 0167's count): one of the 10 "in doubt" rows, `doubt_007`, was in doubt
> only because "c. 1220" did not parse. The result stands as read.

- **Commits** (all on `agent-c`):
  - **The census:**
    - `8181332e` in progress: the census's script and its made cases;
    - `f609be00` the census's rules after the pilot, with Cowork's 03:25 ruling;
    - `a9e9c0d4` item 0, the census;
    - `17ee6470` and `c9aeb782` items 2b and 2c's census read.
  - **The check and its replay:**
    - `e8063ff6` item 1 behind `CB_WORLDS_AGREE`;
    - `06adc345` and `3c4f6d18` the offline replay and its logs;
    - `e07f9532` and `7dc40812` item 0b, the census corrected;
    - `6fca7d8a` items 1b and the amended 2c;
    - `2f1380d6` the replay on the corrected census, the draw, the scorer and the bench.
  - **The counts:** `7dcedde4` the counts; `e726478d` item 2b's scorer rule.
  - **The freeze and the reads:**
    - `989fcf9f` **the freeze** (Cowork's names, floors and lines, 06:19; the unseen rows drawn beyond the classes);
    - `59791bde` **the set pinned** (sha256 `1cdacfc33f795dc09e2761397683d68f1c12c7a4165ae558be197522ad88cffa`);
    - `3355b8c7` the acceptance read in each arm, and the scorer's by-id branch corrected after the row;
    - `4cfae806` 0162's two sets with the flag on;
    - `d481b663` 0162's two sets with the flag off;
    - the commit that adds this Report.
  - **Merges of master:** `34712130`, `90b947ab`, `9ba48caa`, `e4dc801f`, `a424c775`, `74bc74cc`.
- **Files:**
  - the check: `cubbyllm/reasoning/worlds_agree.py`, `worlds_agree_rules.py`, `worlds_agree_say.py`;
  - its hooks:
    - `ask_memory.py`, the hook in `_checked`;
    - `cubby_serve/build.py`, the store handed in;
    - `cubby_serve/board/store_client.py`, `entity`;
    - `speech/audience.py`: `worlds_agree` is provenance;
    - `reasoning/sleep.py`: the two reasons are routed to latent_audit;
  - validation: `census_0163.py`, `census_places_0163.py`, `replay_0163.py`, `builders/worlds_set_0163.py`,
    `score_0163.py`, `bench_0163.py`, `regression_0163.py`;
  - tests: `tests/reasoning/test_worlds_agree_0163.py`; in `tests/validation/`, `test_census_0163.py`,
    `test_census_places_0163.py`, `test_replay_0163.py`, `test_score_0163.py`, `test_worlds_set_0163.py` and
    `test_regression_0163.py`.
- **Tests:**
  - At the freeze, tests/reasoning, speech, serve and validation and the guards: 2,537 passed, 29 skipped.
  - After the master merge (`74bc74cc`, docs and logs only), the same suites: 2,541 passed, 29 skipped.
  - One earlier run failed `tests/reasoning/test_place_relation_loop.py::test_the_loops_sibling_retry_keeps_the_placement`,
    once. It was not reproduced in four runs: alone, its folder, with `tests/validation`, and the whole suite again.
    A flaky test; the merge brought no code.
  - The 0163 tests: `tests/reasoning/test_worlds_agree_0163.py`, `tests/validation/test_score_0163.py`,
    `test_worlds_set_0163.py` and `test_regression_0163.py`, on made cases.
- **Measured.**
  - **The reads:** the pinned set (142 rows), once in each arm, from a clean worktree at `59791bde`:
    - served `acc0163_served_2026-12-26.jsonl`, 06:55 to 07:15;
    - stage `acc0163_stage_2026-12-26.jsonl`, 07:15 to 07:36.

    The scores: `acc0163_{served,stage}_2026-12-26.score0163.json`, beside the frozen scorer's
    `.score0163_frozen.json`. The lines are on the 90 rows asked in 0162's wordings.

    | line | served | stage |
    |---|---|---|
    | kill: a wrong answer certified | 0 | 0 |
    | kill: a certified answer where the worlds disagree | 0 | 0 |
    | agree right, at least 33 of 40, and the check refuses none | **35**, none refused | **35**, none refused |
    | disagree refused with both values and both worlds named, at least 27 of 40 | **37** | **36** |
    | in doubt, 0 of 10 show a value from the side in doubt: the frozen scorer | 0 | 1 (`doubt_001`) |
    | in doubt, the same: the scorer corrected after the row | **0** | **0** |
  - **By property** (P19 / P20 / P569 / P570):
    - agree right: 10 / 7 / 10 / 8 in each arm;
    - disagree both shown: served 9 / 10 / 9 / 9, stage 9 / 9 / 9 / 9.
  - **Every miss in the agree and disagree lines was refused before the check:**
    - agree: plan_does_not_cover_question 3, no_plan 2, in each arm;
    - disagree, served: ambiguous_hop 2, no_plan 1;
    - disagree, stage: ambiguous_hop 1, no_plan 1, plus 2 rows of the set fault below.
  - **`doubt_001`, corrected after the row was seen** (Cowork, 07:44, as in 0155's one row and 0158's scorer line).
    - The turn: placed by id, it showed the store's own date, 26 August 1797, and said the encyclopedia's entry may
      be another person, as item 2c asks.
    - The encyclopedia holds that date too, among its two, 6 September and 26 August 1797.
    - The scorer's by-name branch leaves out a value both sides hold. Its by-id branch read that from the said
      branches, which are empty in a refusal.
    - The by-id branch now does as the by-name one, with a made case of the row's shape. Only `doubt_001` changes,
      in either arm.
  - **The set fault, listed, not rebuilt (the set is spent):**
    - The builder kept the replay row's single `wiki` value. For 12 of the 78 rows drawn from the replay, the
      encyclopedia holds two or more values.
    - Two stage disagree rows score "the wiki world's value not among the branches" from it: `disagree_P19_007`
      (Shaaban Bin Robert) and `disagree_P569_007` (Evelyn Nesbit). Both replies name both values and both worlds.
    - The line holds either way.
  - **The year question (`f_annee`), counted apart:**
    - 12 of the 20 date rows in the disagree class have a wiki date in the store's year.
    - Asked by the year wording: 2 rows.
      - `disagree_P569_006` (Bernardino Ramazzini): 4 October against 3 November 1633. Refused with both dates in
        each arm, though the year asked agrees. That is the cost, 1 row.
      - `disagree_P569_007` (Evelyn Nesbit) is counted by the set fault: the encyclopedia's differing value is 1885.
  - **0162's two sets, flag on** (`reg0163_on_*_2026-12-26`), against their latest reads before this order, by
    0162's scorer row by row (`regression0163_*_2026-12-26.json`):

    | set, arm | rows | changed | right lost | new wrong |
    |---|---|---|---|---|
    | acceptance, served | 475 | 1 | 0 | 0 |
    | acceptance, stage | 475 | 1 | **1** | 0 |
    | dev, served | 210 | 0 | 0 | 0 |
    | dev, stage | 210 | 0 | 0 | 0 |

    - The one row, in both arms, is `birthplace_of_006` (Clark Wissler), caused by the check.
    - **Served:** 0162's kill (Cambridge City Indiana certified, wrong) is now refused: "My sources disagree:
      Cambridge City Indiana according to my encyclopedia, Hagerstown according to my reference database." 0162's
      served kills go from 1 to 0.
    - **Stage:** 0162's stage arm placed him by id and answered Hagerstown, right. The check refuses it with the
      same line, because the encyclopedia holds Cambridge City. A right answer lost to the check: the line missed
      (the Verdict above).
  - **0162's two sets, flag off** (`reg0163off_*_2026-12-26`, 08:54 to 09:36, after Code A's 0147 read;
    `regression0163off_*_2026-12-26.json`): **no row changes.**

    | set, arm | rows | changed |
    |---|---|---|
    | acceptance, served | 475 | 0 |
    | acceptance, stage | 475 | 0 |
    | dev, served | 210 | 0 |
    | dev, stage | 210 | 0 |

    No record carries the check's note.
  - **Live fetches:**
    - Three served acceptance rows got an API error body at HTTP 200 on their first try and were retried once,
      cleanly: `disagree_P19_004`, `unseen_08_000` and `unseen_08_002`.
    - Every other read: no failed, refused or errored call.
    - My 429s from the query service (the 0147 check) came from a separate service, after those three rows, and
      reached no read.
  - **Unseen wordings** (52 rows, no line). The refusal reasons, by wording, the same in each arm unless noted:

    | wording | of 6 | reasons |
    |---|---|---|
    | What birth date do you have for {S}? | right 3 | worlds_disagree 3 |
    | Which town saw the birth of {S}? | 0 | unknown_relation 6 |
    | Name the town where {S} died. | 0 | served: no_plan 4, plan_does_not_cover_question 2; stage: plan_does_not_cover_question 6 |
    | Which date did {S} pass away on? | 0 | no_plan 4, plan_does_not_cover_question 2 |
    | {S} est né dans quelle ville ? | 0 | no_plan 5, ambiguous_relation 1 |
    | Quelle ville a vu mourir {S} ? | 0 | plan_does_not_cover_question 6 |
    | Quelle date de naissance donnes-tu pour {S} ? | 0 | emit_error (unknown slot $N1) 3, plan_does_not_cover_question 2, no_plan 1 |
    | {S} est mort quel jour ? | 0 | no_plan 4, unknown_relation 2 |
    | Where was {S} actually born? (in doubt, of 4) | — | served: retrieval_exhausted 4; stage: subject_in_doubt 1, retrieval_exhausted 3 |

    - The kills held on every row.
    - It is a plain coverage gap: 8 of the 9 wordings are refused before the check, every row.
  - **What is shown in each refusal:**
    - Refusals with two or more values: served 43 (worlds_disagree 40, ambiguous_hop 2, subject_in_doubt 1);
      stage 42 (worlds_disagree 41, ambiguous_hop 1).
    - Each record keeps the check's note: what it saw, what it showed, by world.
  - **Times:** served 911 s over 142 turns, mean 6.4 s, at most 18.0 s; stage 1,005 s, mean 7.1 s, at most 11.0 s.
- **The census (item 0, corrected in 0b).**
  - The first run (`census_0163_2026-12-26.json`) is **wrong** on relations of the form "so" ("s is the location of
    o"). It read them as s's property, the wrong way round: 2,109 of its 10,959 rows not the same, and 144 on mixed
    forms.
  - The corrected run (`census_0163b_2026-12-26.json`, 28.1 min) reads them as o's.

  | totals | first (wrong on so) | corrected |
  |---|---|---|
  | same | 12,714 | 15,362 |
  | differ | 10,754 | 10,359 |
  | more words | 190 | 235 |
  | coarser | 15 | 15 |
  | shared name | 5,403 | 5,989 |
  | no value under the name | 65,016 | 70,479 |

  - P19, P20, P569 and P570 are identical in both runs.
  - Where the fix shows (compared, same):
    - P40, child: 475 and 4 before, 757 and 583 now;
    - P26, spouse: 1,439 and 914 before, 1,835 and 1,545;
    - P36, capital: 84 and 0 before, 270 and 241.
- **The replay of the check on the corrected census** (`replay_0163b_2026-12-26.json`):

  | property | worlds_disagree | subject_in_doubt | certified, agree |
  |---|---|---|---|
  | P19 | 585 | 32 | 2,056 |
  | P20 | 282 | 18 | 969 |
  | P569 | 133 | 23 | 2,965 |
  | P570 | 98 | 21 | 2,185 |

  - Every row the census reads as the same is certified.
  - Not one-value properties, unchanged: 10,850.
- **The counts** (`cnt0163_{served,stage}_2026-12-26`, at `2f1380d6`; 90 rows with their own salt; no kill in either
  arm):
  - agree right: 37 of 40 in each arm;
  - disagree refused with both shown: served 32 of 40, stage 33;
  - in doubt, a value from the side in doubt shown: 0 in each arm.
- **Rules written after rows were seen** (each with its made case):
  - the census's rules after the pilot (`f609be00`): exact and folded name hits, and "more words" read against the
    store's containers;
  - the shared-name rule (2c): namesakes in doubt are set aside; one item left is checked as one; none left, or
    several whose values conflict, is subject_in_doubt;
  - after the counts read:
    1. a fact learned from the store's own live source is no world's claim;
    2. the scorer's place rule (2b on the scorer's side);
    3. the scorer compares the census's raw wiki value without spaces;
    4. the scorer does not count a store name inside a shown wiki value as the side in doubt;
  - after the acceptance read: 5. the scorer's by-id branch leaves out a value both sides hold (`doubt_001`, above).
- **Withdrawn:** the census's "most place differences are a finer or coarser place". Nested is 215 of P19's 876
  place rows (`census_places_0163_2026-12-26.json`).
- **The records:**
  - Both reasons go to `latent_audit` beside `contested` (`sleep.ROUTES`). No CheezML code is new.
  - The check's note (`worlds_agree`) is provenance, so the person never sees it (`for_user`).
- **The limit:** items and dates only. A quantity, a string or a coordinate is not compared.
- **Not verified here:**
  - Every row was asked as a first ask, on the store a fresh boot gives. A store that has learned facts over days
    was not read with the flag on.
  - Quantities, strings and coordinates: the check does not compare them.
  - Comparing a date at the precision asked (the year, for `f_annee`): a later order.
  - The flag stays off for users. Turning it on is Nick's.
- **Found on the way:**
  - **A fault in the served preset today:**
    - The wiki world's BORN_ON and DIED_ON hold non-dates: 48 of the corrected census's P569 rows not the same, and
      30 of P570's.
    - With the flag off, the served walk certifies them ("Edna Texas" as Candy Barr's date of birth).
    - Order 0164 (on master) rejects them at load.
  - The wiki world holds two place-of-birth values for some subjects (Tan Malaka). In this set, 12 of the 78 rows
    from the replay have two or more encyclopedia values (the set fault above).
  - 0162's served arm certified a second disagreement: `f_ou_fin_011`, scored "changed" there, where the worlds hold
    Morales, Cauca and Suárez (`replay_0163_2026-12-26.json`).
  - **For later orders, not now (Cowork, 07:44):**
    - The reply's language should come from the question with the subject's name taken out. `unseen_02_005` was
      asked in English and answered in French: `guess_lang` read « De La » in "Rene Robert Cavelier Sieur De La
      Salle". That is 1 of the 49 and 51 check refusals.
    - The values should be grouped by world: « 6 septembre 1797 selon mon encyclopédie, 26 août 1797 selon mon
      encyclopédie ».
    - The unseen wordings' coverage gap (the table above).
  - **My process faults, none of them in the reads:**
    - I did not queue the flag-off reads with the others; they ran after Code A's 0147 read, on Cowork's word.
    - I edited the runner while it ran, which lost the dev served read's end line and copy. The bench itself ended:
      210 rows, no traceback, copied by hand.
- **Questions:** none for this order. 0147's live-Wikidata check (Cowork, 07:09) follows by the API after every card
  read.
