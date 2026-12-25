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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
