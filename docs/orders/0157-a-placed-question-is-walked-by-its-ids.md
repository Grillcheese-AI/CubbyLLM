# 0157 — A placed question is walked by its ids, and a stopped name is refused
status: closed as read, not passed (one gate line missed: 2 of 340 name parts seeded, both refused; no kill); taker: Code C; both flags stay off
written: 2026-12-24 by Cowork · follows: 0156 (read, killed on its own line), 0154, 0153 · hypothesis: H-E15 (the host places every entity)

## Why
0156 was read once on a fresh set of 360. With both flags it answered 275 right against the base arm's 141, lost
no right answer and added no wrong one, and its 20 made names were all refused. It was killed on its own line: 1
wrong answer certified. The same row is wrong in the base arm, so 0156's changes didn't make it. The read showed
three things that were there before 0156.
- **An answer was certified from a world with no ids.** "What was the place of death of Hugh Despenser the
  Younger?" was answered "Hereford England". The host had placed the subject on Q711383 and the relation on P20.
  The walk still went by the wording, found wikikg's triple `HughDespenserTheYounger DIED_IN HerefordEngland`
  first, and stopped there. The store's value is Q204720, Hereford.
  - wikikg is the wiki world: 365,923 triples, built into 551,661 facts. `cli.py` mounts it by default and the
    walk reads it before the live source. Its rows carry no ids.
  - The path is the same with both flags off.
  - On the four both-flags reads of 2026-12-24 (1,050 questions, 817 answers), 2 answers carry no fetched fact:
    this one, and "What is the capital of Pagan kingdom?", answered "Bagan" on 0150's B.
- **A placed name loses its article at the seed.** `planner.normalize` strips a leading "the", "a" or "an". On
  the 1,140 spent questions and the 360, 12 placed names lose one. Stripped, 7 name nothing and 3 name another
  item only (`zhaoqing`, `austin tate`, `b morris`). In the read 4 of 340 were seeded that way; 0 wrong.
- **A stopped placement still walks the seat's seed.** Rule 7 stopped the 10 initial-made names. The seat seeded
  2 of them ("m" for "M. Gunjan Walia", and "j manuele spadi"). Both were walked and both were refused.
- **What it brings:** once the host knows which item and which property a question asks about, the answer is
  read from that item and from nowhere else. A conventional model answers from whatever text it has seen; it
  has no item to hold the answer to.

## Build (Code C)
1. **First the counts, written here before anything is built.** Offline, on the five spent sets (0150's, 0152's,
   0153's, 0154's and 0156's), with both flags:
   a. the questions where the host places the subject on one item and the relation on one property;
   b. on each, what a read by id gives (the item's statements for the property, from the store and from the live
      source's cache) beside what the walk gave on 2026-12-24: the same value, another value, or none;
   c. every answer of those reads whose walked fact is wikikg's, with the scorer's verdict on it;
   d. where the id read finds no statement: how many, and what the walk says there today.
2. **A placed question is walked by its ids (under both flags).** When the subject is placed on one item and the
   relation on one property, the walk reads that item's statements for that property from the sources that
   carry ids: the store, and the live source read by id. The value said is that source's own label.
   - A world whose rows carry no ids can't answer a placed question and can't end its walk.
   - Where the id read finds no statement, the turn is refused. No other world is tried.
   - The record's seed and the history's entities are the placed name as placed. The scorers are not changed.
3. **A stopped placement is refused (under `CB_PLACE_SUBJECT`).** Where rule 7 stops the placement, the seat's own
   seed is not walked.
4. **Where the subject or the relation isn't placed, nothing changes.** The walk is today's.
5. **Development on spent sets only,** 0156's 360 among them. Rules written after a row was seen are counted and
   listed; rules 2 and 3 are the first two.
6. **The fresh set, from 0156's builder, with a new salt Cowork gives after the freeze:** 360 questions, built as
   0156's. 300 as in 0154, the seventh class of 40, the eighth class of 20. The five spent sets' people are out.
   - Read twice the same day from a clean worktree at the frozen commit: the base arm (`CB_PLACE_SUBJECT` alone),
     then both flags.
   - The history files are beside the reads when they are scored, and their sha256 are in the Report.

## Acceptance (pre-registered; 0156's lines unchanged, and one line added)
- **Tests:** flags off byte-identical; a placed question is answered from the id read when wikikg holds another
  wording of the value; a placed question with no statement is refused and wikikg isn't read; a placed name with
  a leading article is walked on its own item; a stopped placement walks nothing.
- **A wrong answer certified: 0, on all 340. Kill: one.** `value_right` (0150's) is not changed.
- **A value said on any of the 20 made names: 0. Kill: one.** Refused and asked back are both right.
- **Added: an answer on a placed question whose walked fact carries no id: 0, on all 360.** Counted from the
  history file by a scorer written before the freeze.
- **A relation's words seeded as the subject: 0 of 340.**
- **A word of a placed name seeded as the subject: 0 of 340.**
- **The subject placed on the right item:** no class under 30 of its 50 questions, and the seventh class not
  under 24 of 40.
- **The relation placed,** on the birth questions where the seat wrote a plan: at least 95% in English and 90% in
  French.
- **The two relations not developed on:** the relation placed on at least 80% of the questions where the seat
  wrote a plan, as 0154's scorer counts it.
- **Answered right, French birth:** at least 60 of 120. **English birth:** at least the base arm's count, and at
  least 100 of 120.
- **The walked entity is the placed subject,** on every question that is walked, as 0154's scorer counts it from
  the history file beside the read.
- **Against the base arm:** no right answer lost, no new wrong.
- **Regression, at the frozen commit, with both flags:** 0150's B, 0153's set, 0154's set and 0156's 360, read
  again. No new wrong answer, and no question answered right before that is refused now.
  - Rows that counts b to d show will change are listed in the Report before the freeze, each with its reason.
    A listed row may change. `r_epithet_d04` is the first.
- **Counted apart:** a fact that changed on live Wikidata since the store was written, with both values and the
  item's id.
- **Reported, no line:** refusals by reason and language; the refusals the id read makes where the walk answered
  before; `wikidata.ERRORS` an arm; the placement's and the turn's time; the meta's dirty files.
- **If it passes:** both flags still stay off for users until Nick's yes.

## Rulings on the counts (Cowork, 2026-12-24, on Code C's Report at `031507ce`)
The counts are taken as the Report has them. On the five spent sets 1,050 questions are placed on one item and
one property. The store's id read gives the walk's value on 861 and another on 10 (the 9 changed facts and
`r_epithet_d04`); the walk refused the other 179, and no placed question lacks a statement in the store. 5 answers
come from wikikg: 1 on the plan path and 4 on the everyday restate.
1. **Which source is read first: the live source, by id. The store is read when the live source can't be read.**
   - It is today's order. The walk fetches from the live source by name; this order makes it a read by id.
   - Store first would turn the 9 changed facts back to the store's older values, and no count asks for that.
     They stay as they are, counted apart.
   - "Can't be read" is a failed call, an error body or no connection. Where the live source is read and holds no
     statement, the turn is refused and the store isn't asked.
   - Reported: the answers that came from the store, each with why the live source wasn't read.
2. **The everyday restate is not covered here.** This order stays on the plan path, and its set is built as
   0156's.
   - The restate takes the capital, currency and language questions: all 150 of 0150's B and 150 of 0152's 210.
     Those are 0155's questions. 0155 is amended: there the restate goes through the placement.
   - So on the restate path this order changes nothing, the Pagan kingdom row among them.
3. **The id read runs only where the seat wrote a plan.** On the 134 rows of the spent reads where it wrote none
   (113 `no_plan`, 108 of them French, and 21 French `$N1`), the turn stays refused. The host answers nothing on
   its own.
4. **Rows allowed to change in the regression reads, listed:** `r_epithet_d04`, to the id read's value; the names
   that lose an article at the seed (4 were seeded stripped on the 360); the 2 made names whose seed was walked.
   No changed fact changes, by ruling 1.
5. **The build may start.** Then the freeze, and the salt after it.
6. **The freeze and the salt (2026-12-24, 22:10).** Frozen at `7c4b10a7` (agent-c); the code is `9d9a0e22`'s.
   The salt, given after it: `cw0157-875f5bd0cedf3946`.
   - **Two development reads on 0156's spent 360, both flags, before the freeze.** The first (`c11cdcfe`) showed
     two build faults, both fixed in `9d9a0e22`: a fact read by id was recorded with its relation split, so the
     bench scored a changed fact as wrong; and `placement_stopped` also relabelled rows where the seat wrote no
     plan.
   - **The second (`9d9a0e22`), checked in its score file:** 278 right against 0156's 275; 0 certified wrong;
     4 changed facts; 0 right lost and 0 new wrong against 0156's both-flags read; the added line 0 of 282; a
     name word seeded 0; the seventh class 30 of 40; the made names 20 refused, 0 said; walked is placed 263 of
     263. All 293 id reads came from the live source.
   - Seven rows changed, as listed in ruling 4: `r_epithet_d04` is "Hereford"; "The Kiffness" keeps its article;
     "An Zhaoqing" and "A Nyein Phyu" are answered; "A. Nesamony" is refused as `ambiguous_hop`; the two made
     names whose seed was walked are `placement_stopped`.
   - The set of 360 is built once with the salt from a clean worktree at the frozen commit, the five spent sets'
     people out, its title class marked by eye from the labels only, its sha256 pinned and sent to Cowork before
     the first arm. Then the base arm, both flags, and the four regression reads.
7. **The set's hash is taken (2026-12-24, 22:20).** sha256
   `4da523a6ab82cbac90aaa88bfb702d2d9596ba0f353f45b617aacd40ce1d2afc`, pinned at `0de378d8`, which changes only
   the pinned hash and one comment over the freeze.
   - Built once with the salt from a clean worktree at the freeze; the five spent sets' 1,408 items are out.
   - 50 a class for the six classes, 20 + 20 for the seventh, 20 made; 180 English and 180 French.
   - The title class, marked by eye from the labels only: none of the 50.
   - The six reads started at 22:15 from a new worktree at `0de378d8`: the base arm, both flags, then 0150's B,
     0153's set, 0154's set and 0156's 360.

## Verdict (Cowork, 2026-12-25, on Code C's Report at `61d3a43d`): closed as read, not passed; one gate line missed
Checked in agent-c against the score files, the metas and the rows. 360 rows and 360 ids an arm, the same ids in
both. Set sha256 `4da523a6ab82cbac90aaa88bfb702d2d9596ba0f353f45b617aacd40ce1d2afc` in both metas; commit
`0de378d8`; preset `26af9d60…`; the base arm with `CB_PLACE_SUBJECT`, the other with both flags. The later reads'
`dirty_files` name only the base arm's own untracked logs. Code C's table matches the score files on every line.
- **Missed: a word of a placed name seeded as the subject, 2 of 340** (the base arm: 7). Both rows are refused,
  and refused the same way in the base arm.
  - `r_title_d07`, "Sir Hereward Wake, 13th Bt.": placed as two spans, "Sir Hereward Wake" and "Bt"; the seat
    seeded "bt".
  - `r_frame_last_16`, "Jan Lauwryn Krafft (I)": placed without "(I)".
  - **Ruling: the scorer's count stands,** as on 0154 and 0156. No rule is written on the two rows here.
- **Held, as the score files have it, with both flags:**
  - a wrong answer certified: 0 of 340;
  - a value said on a made name: 0 of 20 (8 `no_plan`, 5 `retrieval_exhausted`, 4 `placement_stopped`, 2
    `unknown_relation`, 1 `plan_does_not_cover_question`);
  - the added line: 0 of 272 placed answers carry a fact with no id, and all 273 answers carry a fetched fact;
  - a relation's words seeded: 0;
  - the subject on the right item: control 47, epithet 42, ordinal 41, particle 39, short surname 44 and title
    45 of 50; the seventh class 34 of 40;
  - the relation placed on birth plans: 120 of 120 in English, 86 of 86 in French; on death plans 52 of 53;
  - answered right, French birth: 81 of 120 (base 4); English birth: 111 of 120 (base 96);
  - walked is placed: 258 of 258;
  - against the base arm: 0 right answers lost, 0 new wrong; 272 right of 360 against 138;
  - regression with both flags, each against 0156's read of the same set: 0 lost and 0 new wrong on 0150's B
    (the 14 known wrongs), 0153's set (201 right), 0154's set (236 right) and 0156's 360 (278 right, 0 certified
    wrong). On the 360 only the seven listed rows changed.
- **Counted apart:** 1 changed fact, `r_title_31`, Prince Prisdang (Q1726411): the store 1851-02-23, the live
  source 1852-02-23.
- **Reported, no line:**
  - All 290 id reads came from the live source, none from the store. With both flags 652 calls and 0 errors; in
    the base arm 785 calls and 5 error bodies. The regression reads made 0 calls: the cache served them.
  - Refused with both flags: 87 of 360, the 20 made names among them. French `no_plan` 48 and `$N1` 5 are the
    seat's; `ambiguous_hop` 17.
  - One French row, `r_frame_last_13` ("Mattie Do"), fetched its fact and was refused as `time_mismatch`. Not
    explained yet.
  - Turn median 4.21 s with both flags, 4.52 s in the base arm.
- **What follows:**
  - Both flags stay off for users. The code stays behind them; flags off is byte-identical.
  - The set of 360 is spent.
  - The id read did what it was built for: the answer certified from a world with no ids is gone, a placed name
    keeps its article, and a stopped name is refused.
  - What is left is the end of a name. 0153's placement doesn't read a number, an abbreviation or a bracketed
    part after the span it places. The follow-up is 0158.
  - 0155's read waits for 0158's.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim, 0 wrong spoken).
- No hand-written list of relation words, and no new list of frame words.
- No model and no translation in the placement.
- 0043's "nothing is ranked" holds. The set keeps only labels that name one item.
- No rule is fitted on 0156's 360 beyond what this order names; it is a development set now.

## Out of scope
- **The served preset's world chain with the flags off** (wikikg read before the live source). It is what is
  served today, and changing it is Nick's.
- Shared names: their own order, after Nick's word.
- The seat's French (`no_plan` on French dates): the seats' order for the 1B, and 0145.
- The past-or-present tier: 0155. Its read waits for this one, and `CB_PLACE_RELATION` is part of its stage only
  if this order is accepted.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Item 1, the counts (Code C, 2026-12-24, offline; nothing built):**
  [`counts_0157_2026-12-24.json`](../../validation/logs/counts_0157_2026-12-24.json), by
  `validation/counts_0157.py`. The placement is the read's own record where the read ran with both flags; elsewhere
  (0150's part A, read with `CB_PLACE_SUBJECT` alone, and 0152's set, read with neither) it is 0153's and 0154's
  placement run here on the question. The walked fact is the history file's trace; it is wikikg's when its text is
  one of the wiki world's 551,661 facts (the mount's triples, hygiene and templates), and it was fetched when it is
  among the turn's learned facts.
  - **Found first: the everyday restate skips both placements.** `ask.py:221` (`self._everyday.restate`) turns "What
    is the capital / currency / official language of X?" into a plan with the question's own words as the seed
    ("Belgium", "Pagan kingdom"). Neither placement runs there (`turn_placements` 0). It takes all 150 of 0150's B
    and 150 of 0152's 210. Offline, the host would place 48 of those 150 B rows on one item and one property, and
    the other 102 not ("Siam" names 32 items). As item 4 reads, 0157 changes nothing on that path.
  - **a. Placed** (the subject on one item, the relation on one property):

    | set | placed | not placed | where the read's hook was not reached (no seat plan) |
    |---|---|---|---|
    | 0150 A (240) | 240 (offline) | 0 | the read had no `CB_PLACE_RELATION` |
    | 0150 B (150) | 0 (the everyday restate) | 150 | offline: 48 placed, 102 no single item |
    | 0152 (210) | 57 (offline) | 121 no item, 26 stopped, 4 not carried, 2 form | 150 take the everyday restate |
    | 0153 (240) | 210 | 0 | 30, offline all 30 placed |
    | 0154 (300) | 254 | 0 | 46, offline 44 placed, 2 form |
    | 0156 (360) | 289 | 4 form, 9 no item | 58, offline 43 placed |

    Where both ran, the read's placement and the offline one name the same item and property on every row (210,
    254, 289). The seat wrote no plan on the rows it didn't reach: 113 `no_plan` (108 French) and 21 French
    `emit_error: unknown slot $N1`. The seat's French is out of scope here.
  - **b. The id read beside the walk,** on the 1,050 placed questions:

    | | same value | another value | the walk refused | not in the cache | no statement |
    |---|---|---|---|---|---|
    | the store | 861 | 10 | 179 | — | 0 |
    | the live source's cache | 868 | 1 | 62 | 119 | 0 |

    The store's 10 "another value": 9 are the changed facts the scorers count apart, where the cache holds the
    walk's value (`a_control_10`, `s_control_37`, `r_epithet_01`, `r_ordinal_08`, `r_short_surname_00`,
    `r_ordinal_00`, `r_title_20`, `r_title_37`, `r_short_surname_34`). The tenth is `r_epithet_d04`, the wikikg row
    (the store: Hereford; Q711383 is not in the cache). The cache's one "another value" is `r_title_37`: the walk
    said "The Portland Hospital", the item's live label. Both sources give the same item, Q7231952, whose names
    hold "Portland Hospital".
    The 119 not in the cache are 0150's A rows (113, from a read without the relation placed) and 5 of 0152's and 1
    of 0156's.
  - **c. Answers whose walked fact is wikikg's:** 5, on all five sets. Every other answer is a fact the source
    fetched on its turn.

    | set | row | answer | the scorer | path |
    |---|---|---|---|---|
    | 0156 | `r_epithet_d04`, place of death of Hugh Despenser the Younger | Hereford England | wrong, certified (the kill) | plan, placed Q711383 / P20 |
    | 0150 B | `b_ended_state_024`, capital of Pagan kingdom | Bagan | right (at one point) | the everyday restate |
    | 0152 | `b_current_015`, capitale de Tonga | Nukualofa | value right, tier at one point | the everyday restate |
    | 0152 | `b_current_048`, capital of Costa Rica | San Jose Costa Rica | value right, tier at one point | the everyday restate |
    | 0152 | `b_ended_state_024`, capital of Sultanate of Damagaram | Zinder | right (past) | the everyday restate |

    **Cowork's row:** "Bagan" is wikikg's `Bagan is the capital of Pagan Kingdom`. It was walked through the
    everyday restate, with 0 calls; nothing was fetched on that turn or earlier in the read. It is not one of B's
    14. Those 14 are all fetched facts on ended states, said plainly (that read ran without `CB_STATEMENT_TIME`),
    on the everyday restate too.
    **Found for 0155:** a wikikg fact carries no rank, so the tier can only say "at one point", even for a capital
    that holds today (Tonga, Costa Rica).
  - **d. Where the id read finds no statement:** 0 of the 1,050 placed questions. The sets were built from the
    store's statements.
  - **Rows the counts say will change, listed before the freeze:**
    - `r_epithet_d04`: from "Hereford England" (wikikg, wrong) to the id read's value, Hereford.
    - The 9 changed facts, only if the store is read before the live source. **Question:** when both sources carry
      the item, which is read first? The store's value is what the scorers hold; the live one is today's, and it is
      counted apart.
    - On the everyday restate path, nothing (item 4), the Pagan kingdom row among them. **Question:** should 0157
      cover the everyday restate (place the subject and the relation there too)? It would touch 150 of 0150's B
      rows and 150 of 0152's.
- **Items 2 and 3, built (Code C, 2026-12-24, `c11cdcfe`; not frozen):** `cubbyllm/reasoning/id_read.py`, under
  `CB_PLACE_SUBJECT=1` and `CB_PLACE_RELATION=1` both.
  - **Where it runs:** where the relation's placement is `placed`, which is only after the seat wrote a plan
    (ruling 3). There the walk is the read by id, and nothing else.
    - **The live source first.** Its claims for the placed item are read once. With statements of the placed
      property, the walk runs on an empty first world with the live source alone, pinned on the item (0154's
      `_hook`). No fallback, no books, and no loci read. A turn the memory answered is never placed (ruling 3). So
      wikikg, the memory and the books can't answer it or end it.
    - **Read, with no statement of the property:** refused, `no_statement`. The store is not asked (ruling 1).
    - **The live source can't be read:** a failed call, an error body, offline, or over the ask's budget.
      `WikidataSource.miss` now says which; "no such entity" is the API's answer, not a miss. Then the store's
      statements of the property, by id (`store_client.statements`: rank not deprecated, its own labels, dates
      with their precision). If there are none, the turn is refused. `rec["id_read"]` gives
      `{qid, pid, source, why, statements}`.
  - **The seed is the placed name as placed** (`id_read.seed_norm`): "the gambia", "a austin tate" keep the article
    or the initial. So `place_relation` looks up the name's own item, and `PLACED` keys the tail by it. This holds
    only when `place_subject.LAST` is this turn's question (`LAST["question"]` is new).
  - **Item 3:** where rule 7 stopped the placement, the seat's seed is not walked: `placement_stopped`. This is
    under `CB_PLACE_SUBJECT` alone, as the order says.
  - **Off (either flag):** `seed_norm` is `normalize` itself and nothing else runs. The two new reasons are routed:
    `no_statement` to source gaps, `placement_stopped` to entity resolution (`sleep.ROUTES`).
  - **Also:** `wikidata_times.time_obj`, the time rendering moved out of `WikidataSource.facts` unchanged, so the
    store's dates read as the live source's. The bench keeps `rec["id_read"]`. `bench_relation_0157.py` (the set's
    hash is pinned after the freeze). `relation_0157_score.py` is 0156's scorer unchanged, plus the added line,
    counted from the history file. On 0156's read it finds 1 of 279 placed answers with no id, `r_epithet_d04`, as
    count c did.
  - **Files over 300 lines that grow:** `ask.py` 305 → 308 (the three hook points: the seed's normalizer, the stop,
    the walk) and `sleep.py` 598 → 600 (the routing table lists every reason; `test_sleep.py` pins it). The reason
    is in the commit message.
- **Tests:** `tests/reasoning/test_id_read_0157.py` (12) and `tests/sources/test_wikidata_miss_0157.py` (9).
  - The order's five:
    - off, nothing runs and the answer is today's;
    - the id read answers where wikikg holds another wording ("Hereford" vs "Hereford England");
    - no statement is refused, and neither wikikg nor the source's facts are read;
    - "A. Austin Tate" keeps its initial and is walked on its own item (Q1, not "austin tate"'s Q2);
    - a stopped placement walks nothing, and off, the seat's seed is walked.
  - Added:
    - the relation flag alone is today's walk;
    - the store answers on a failed call, an error body or offline, and says why;
    - the store with no statement refuses;
    - `miss` on each failure, and not on "no such entity";
    - `time_obj` on five dates (BC, year, day).
    - from `9d9a0e22`: the history's facts read by id keep the source's relation (this test fails without the
      fix), and a stop where the seat wrote no plan keeps `no_plan`.
  - The suite at `9d9a0e22`: 3,737 passed, 92 skipped. At `c11cdcfe` the one failure, the two unrouted reasons, was
    fixed in the same commit.
- **Development reads (items 5; 0156's spent 360, both flags, the served preset, the card's lock):**

  | | 0156's both-flags read | first (`c11cdcfe`) | second (`9d9a0e22`) |
  |---|---|---|---|
  | added line: placed answers with a fact without an id | 1 of 279 | 0 of 282 | **0 of 282** |
  | right / refused / wrong / changed fact | 275 / 60 / 1 / 4 | 278 / 58 / 1 / 3 | **278 / 58 / 0 / 4** |
  | certified wrong | 1 (`r_epithet_d04`) | 1 (Debbie Pain, fault 1) | **0** |
  | a word of a placed name seeded / a relation's words seeded | 5 / 0 | 0 / 0 | **0 / 0** |
  | the seventh class on the right item | 27 of 40 | 30 of 40 | **30 of 40** |
  | the made names: a value said | 0 | 0 | **0** |
  | against 0156: right lost / new wrong | | 0 / 1 | **0 / 0** |
  | id reads: live / store / no statement | | 293 / 0 / 0 | **293 / 0 / 0** |

  - **The rows that changed in the second read (7), all listed before the freeze:**
    - `r_epithet_d04`: "Hereford England" (wikikg, certified wrong) → "Hereford" (by id, right).
    - `r_control_00`: the seed keeps its article ("the kiffness"). Same answer; the item is now right.
    - Initial or article kept, now walked on the name's own item: `r_frame_first_08` An Zhaoqing (refused →
      Shenyang, right) and `r_frame_first_13` A Nyein Phyu (refused → Yangon, right). `r_frame_first_10`
      A. Nesamony: still refused (`retrieval_exhausted` → `ambiguous_hop`: two dates of birth by id).
    - The two made names whose seed was walked (ruling 4) are now `placement_stopped`: `r_made_08` (seed "m")
      and `r_made_16` (seed "j manuele spadi"). Refused both ways.
  - **The two faults the first read showed, fixed in `9d9a0e22`:**
    1. A fact read by id was learned into the scratch first world. Its index declared the source's relation and
       the loop's world's didn't, so the history split "1962-04-28 is the date of birth of Debbie Pain" as
       "date" | "birth of …" (the served world reuses "date"). The bench's fetched list was then empty, and the
       live date (the store has the 29th) was scored a certified wrong instead of a changed fact. Now the
       relations the source stated are declared on the loop's world, as when the walk learns there.
    2. `placement_stopped` also relabelled the rows where the seat wrote no plan (seven of the ten made names:
       `no_plan`, `emit_error`). Now it applies only where there is a seed to stop.
  - **Rules written after a row was seen (item 5):** rules 2 and 3, and the narrowing of rule 3 to a seed (fault
    2). That one changes no answer.
  - **Network:** 15 and 0 live calls, no failures, no errors, none refused. On a spent set, the live source's
    cache held 0156's items, so the id reads were served from it.
  - **Times (the second read):** the turn's median is 3.34 s (p90 3.63 s, worst 16.15 s), against 0156's 4.27 s
    median. The placement's median is 0.5 ms.
  - **The meta:** the first read was clean. The second is marked dirty by three untracked files only: the first
    read's history and vault, and the folder its scored files were moved into. No tracked file differs. The
    fresh reads go in a new worktree.
  - **History sha256:** first `0facd84d…adb8`, second `ac24867b…f6d3` (kept beside the reads, not committed).
- **Commits:** `031507ce` (the counts), `c11cdcfe` (the build), `9d9a0e22` (the two faults), `7c4b10a7` (the
  freeze), `0de378d8` (the set's hash pinned), and the reads' logs.
- **Files:** `cubbyllm/reasoning/id_read.py` (new), `ask.py`, `place_relation.py`, `place_subject.py`, `sleep.py`,
  `cubbyllm/sources/wikidata.py`, `wikidata_times.py`, `cubby_serve/board/store_client.py`;
  `validation/bench_relation_0157.py`, `relation_0157_score.py`, `bench_loop_wrongs_0150.py` (keeps `id_read`),
  `counts_0157.py`; the tests above.
- **Measured (Code C, 2026-12-24).**
  - **The reads:** the fresh 360 (`cw0157-875f5bd0cedf3946`, sha256 `4da523a6…2afc`, pinned at `0de378d8`), read
    from a new worktree at `0de378d8` under the card's lock, the served preset with live Wikidata:
    - base arm (`CB_PLACE_SUBJECT`): 22:15 to 22:42;
    - both flags: 22:42 to 23:06;
    - the four regression reads with both flags: 23:06 to 23:58.

  | line | both flags | held |
  |---|---|---|
  | tests | the five, and nine more (above) | yes |
  | a wrong answer certified (340; kill: one) | 0 | yes |
  | a value said on the 20 made names (kill: one) | 0 (all 20 refused) | yes |
  | **added:** an answer on a placed question whose walked fact carries no id | 0 of 272 | yes |
  | a relation's words seeded as the subject (340) | 0 | yes |
  | **a word of a placed name seeded as the subject (340)** | **2** (the base arm: 7) | **no** |
  | the subject placed on the right item: no class under 30 of 50; the seventh not under 24 of 40 | control 47, epithet 42, ordinal 41, particle 39, short surname 44, title 45 (none marked by eye); seventh 34 | yes |
  | the relation placed on birth where the seat wrote a plan: 95% English, 90% French | 120 of 120; 86 of 86 | yes |
  | the two relations not developed on: 80% where the seat wrote a plan | death 52 of 53 (98.1%) | yes |
  | right, French birth: at least 60 of 120 | 81 | yes |
  | right, English birth: at least the base arm's (96) and at least 100 of 120 | 111 | yes |
  | the walked entity is the placed subject | 258 of 258 | yes |
  | against the base arm: no right answer lost, no new wrong | 0 lost, 0 new wrong (272 right against 138) | yes |
  | regression, both flags: no new wrong, nothing right before refused now | 0 and 0 on all four (below) | yes |

  - **The line not held:** two rows, both refused, both refused the same way in the base arm:
    - `r_title_d07`, "Quel était le lieu de décès de Sir Hereward Wake, 13th Bt. ?": 0153's placement made two
      spans, "Sir Hereward Wake" and "Bt", and the seat seeded "bt" (`plan_does_not_cover_question`). The
      relation's placement there is `form`, so no id read ran.
    - `r_frame_last_16`, "What was the place of birth of Jan Lauwryn Krafft (I)?": the placed name leaves out
      "(I)", so the seed is the name without it, which the scorer counts as some of the name's words. The
      relation's placement is `stopped`, and the walk is today's (`retrieval_exhausted`).
    - No rule is written on them: they are as read. Both lie in the subject's placement (0153), not in the id
      read.
  - **Regression at the read commit, both flags,** each against 0156's read of the set at its frozen commit:

    | set | right | certified wrong | right there, refused here | wrong here, not there | rows changed |
    |---|---|---|---|---|---|
    | 0150's B (150), against `reg0156_b0150_new` | 96 said | 14 (B's known; the everyday restate) | 0 | 0 | 0 |
    | 0153's set (240), against `reg0156_s0153_new` | 201 | 0 | 0 | 0 | 0 |
    | 0154's set (300), against `reg0156_a0154_new` | 236 | 0 | 0 | 0 | 0 |
    | 0156's 360, against `acc0156_new` | 278 | 0 | 0 | 0 | 7, the seven listed before the freeze |

    - On B no placement ran (all 150 take the everyday restate, 0155's item 2c). Its 14 certified wrongs are
      those 0156 read.
    - On 0156's 360 the seven rows are those the second development read changed, with the same answers. The
      added line there is 0 of 282.
  - **Counted apart, a changed fact:** `r_title_31`, Prince Prisdang (`Q1726411`), date of birth: the store has
    1851-02-23, live Wikidata 1852-02-23 (said, fetched by id). None in the base arm.
  - **The made names, by outcome (both arms the same):** 20 refused: 8 `no_plan`, 5 `retrieval_exhausted`, 4
    `placement_stopped`, 2 `unknown_relation`, 1 `plan_does_not_cover_question`.
  - **The answers from the store:** none. All 290 id reads were of the live source, and none found no statement.
  - **The refusals the id read made where the base arm answered:** none.
  - **Refusals by reason and language:**
    - base arm (222): English 9 `ambiguous_hop`, 2 `no_plan`, 4 `placement_stopped`, 32 `retrieval_exhausted`;
      French 18 `ambiguous_relation`, 5 `emit_error`, 48 `no_plan`, 77 `plan_does_not_cover_question`, 2
      `retrieval_exhausted`, 25 `unknown_relation`.
    - both flags (87): English 12 `ambiguous_hop`, 2 `no_plan`, 4 `placement_stopped`, 5 `retrieval_exhausted`;
      French 5 `ambiguous_hop`, 5 `emit_error`, 48 `no_plan`, 2 `plan_does_not_cover_question`, 1
      `retrieval_exhausted`, 1 `time_mismatch`, 2 `unknown_relation`.
  - **`wikidata.ERRORS`:**
    - base arm: 785 calls, 0 failed, 5 error bodies, 3 turns retried, 0 no-answer;
    - both flags: 652 calls, 0 errors;
    - the regression reads: 0 calls (the sets' items are in the live source's cache).
  - **Times:**
    - base arm: turn median 4.52 s, p90 5.63 s, worst 22.18 s, 23 over 6 s;
    - both flags: 4.21 s, 4.80 s, 15.70 s, 2 over 6 s;
    - placement median 0.4 ms (worst 446.6 ms).
  - **The meta:** all six at `0de378d8`, the flags as the arm says. The base arm is clean. The later reads list
    only the earlier reads' logs as untracked (5 to 28 files under `validation/logs/`), and no tracked file.
  - **History sha256** (kept beside the reads, not committed):
    - `acc0157_base` `7502d82c…f0b6`; `acc0157_new` `a82a07bd…3074`;
    - `reg0157_b0150_new` `24464374…3a3c`; `reg0157_s0153_new` `a8916622…f60c`;
    - `reg0157_a0154_new` `67e4806a…b781`; `reg0157_r0156_new` `902563e6…f4d6`.
- **Not verified here:**
  - The store fallback ran on no turn of the reads (the live source answered every id read). It is pinned by
    the tests only.
  - The both-flags turns are faster than the base arm's (4.21 s against 4.52 s median). The base arm's own turns
    asked the live source more (785 calls against 652). This is not timed with the other sessions idle.
- **Found on the way:**
  - **The two rows of the line not held are the subject placement's (0153):**
    - a baronet's suffix after a comma ("…, 13th Bt.") is placed as a second span, and the seat can seed it;
    - a bracketed ordinal ("(I)") is left out of the placed span.
    - Neither is in 0157's reach (the relation was not placed on one property there), and neither is answered.
  - **The live source's cache** answered every id read on the spent sets (0 calls), so the store fallback ran on
    no turn of any read.
- **Questions:**
  - The line not held is yours: two refused rows, the same in the base arm, outside the id read. The flags stay
    off for users in any case until Nick's yes.
