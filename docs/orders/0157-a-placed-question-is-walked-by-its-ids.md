# 0157 — A placed question is walked by its ids, and a stopped name is refused
status: in progress (Code C, 2026-12-24); taker: Code C; the counts are ruled on (2026-12-24), the build started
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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
