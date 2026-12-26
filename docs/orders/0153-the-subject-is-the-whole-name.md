# 0153 — The subject is the whole name: the host places it, a word of it is never taken alone
status: done (Cowork, 2026-12-24: accepted; the full suite green after the merge of master, 3658 passed, 92 skipped). CB_PLACE_SUBJECT stays off for users until Nick's yes; taker: Code C (2026-12-23)
written: 2026-12-23 by Cowork · follows: 0150 (which measured it), 0017, 0147 (which works beside it) · hypothesis: H-E15 (the host places every entity)

## Why
0150 read the served loop once on 240 questions about people's place and date of birth. Each name is the label of
exactly one item in the store.
- **A word of the name is taken as the subject.** On names with an epithet, an ordinal, a particle, a title or a
  short shared surname, the subject was placed on the wrong item 135 times in 200, against 14 in 40 for plain names.
- **Five answers were wrong and certified,** each built on a word of the name: "walker" gave Southgate for someone
  born in St. Louis; "joseph" gave Nazareth for someone born in Toulouse. None in the control. Certified is not correct.
- **The relation is taken as the subject.** "Date of birth" was seeded as the subject on 44 of the 120 date
  questions, and refused.
- **Few are answered at all:** 24 right of 240, and 8 of 40 on plain names.
- Mounting the store changed none of it.

**What it brings:** "Catherine the Great," "Louis XIV" and "Charles de Gaulle" are how people name people. Today a
word of such a name can send the answer to someone else. With the host placing the whole name first, the question is
about the person asked for, or it's asked back.

## Build (Code C)
Mechanisms only. No list of epithets, titles or particles.
1. **The host places the subject before anything is seeded.** It takes the longest span of the question that is an
   item's label or alias in the store's index. The seat's own seed is kept only when it is that span.
2. **A word inside a placed name is never seeded on its own.**
3. **A relation's words are never a subject** ("date of birth," "capital"): the words that bound the relation are
   not offered as a name.
4. **A span that names several items is asked back, as now.** Resolving it belongs to 0147.
5. **Behind one flag, off by default.** The served preset isn't changed by this order.
6. **Development is on 0150's set** (spent as a measurement). Rules written after a row was seen are counted and
   listed.

Before building, Code C writes to Cowork: where the label index comes from when the store isn't mounted, what this
costs a turn, and whether a line below is wrong.

**Answered on 2026-12-23, and agreed:**
- The fault is in the host's slot table: the worlds' known names are placed first, and the question's own name is
  dropped where it overlaps one. The fix goes there, before the seat sees the question.
- The label index is the store's own name lookup, from the store on disk, mounted as a world or not. The serving
  side hands the loop a lookup function; the loop opens nothing itself.
- Spans are tried longest first, and a hit ends the search inside it. A question with no capitalised run is capped
  at 24 lookups.
- A relation's words come from the source's property table, not a list.
- With no store on disk, the capitalised run is kept whole over any shorter span inside it. That path is covered
  by tests and reported on 0150's set, not gated.

## Acceptance (pre-registered)
A fresh set from 0150's sampler, the same six classes of 40, with a salt Cowork gives after the build is frozen.
0150's items are excluded. It is pinned by hash and read once, with the flag on.
- **A wrong answer certified: 0. Kill: one.**
- **A word of a placed name seeded as the subject: 0 of 240.**
- **A relation's words seeded as the subject: 0 of 240.**
- **The subject placed on the right item:** at least 180 of 240, and no class under 24 of 40.
- **Answered right:** at least 50 of 240, place of birth and date of birth reported apart.
- **Regression, on 0150's B classes read again with the flag on:** no new wrong answer; no question placed right
  with the flag off and placed wrong with it on; every change listed.
- **Reported, no line:** a turn's added time (the median and the worst), and how many questions reach the cap on
  index calls.

**Two lines changed on 2026-12-23, before anything was built,** on Code C's reading of 0150's set:
- "Answered right: at least 96" asked more than placement can give. With the whole name seeded, 24 of 61 were
  answered, and none of the 12 date questions: those are refused on the relation's side ("date of birth" against
  the plan's "birth"; the French relation words). The line is now what placement alone can reach.
- "The B classes give the same counts" would have failed on an improvement: 16 of B's refusals come from placement
  and should now be answered.

**Added on 2026-12-24, before the freeze,** from 0152's read. Two answers there were certified on a shared name:
"Siam" was placed on Thailand, which holds it as an alias, and "Gambie" on today's Gambia. Each was picked by the
asked relation, with no ask-back.
- **Build, item 4, made exact: 0043's rule holds at placement.**
  - The asked relation narrows the items that carry the name to those that carry the relation.
  - If more than one is left, 0043 decides, unchanged: nothing is ranked, two of a kind are never separated, and
    they are asked back with each named in full, or said once when they all give the same value.
  - The relation never picks one of several that all carry it. Search order decides nothing.
- **Code C first traces the two rows** through 0043's rule: which step picked, and whether the rule is on in the
  served path. Development for this is 0152's set, which is spent.
- **The sampler records on every question** how many items carry the asked name, and how many of them carry the
  asked relation.
- **A line added:** a value said on a shared name while more than one namesake carries the relation and their
  values differ: 0 of 240. Kill: one. It holds whichever item the set took as the truth.
- **Reported, no line:** the shared-name questions by outcome (asked back; one fits and answered; agreed and said
  once; refused).

**Withdrawn the same day, before the freeze,** on Code C's count on 0152's spent set. The block above asked too
much, and it was Cowork's error to add it uncounted.
- **What the count showed:** of the 150 B questions, 18 carry a value on a name shared by items that carry the
  relation, when every exact name counts (Canada, France, Taiwan, Armenia, Vietnam, Siam), and 5 when only labels
  count (Canada, Palestine, Gambie). The rule as written would ask "which Canada?" for the capital of Canada.
- **The added line can't fire here:** this order's set keeps a person only when the label names one item, so no
  row has more than one carrier.
- **So:** the rule at placement (item 4 "made exact") and the added kill line are withdrawn from this order. Item 4
  stands as first written.
- **Kept:** the sampler records the namesakes and how many carry the relation, and the scorer counts the values said
  on a shared name. Both are reported, with no line.
- **Shared names get their own order.** It waits for Nick's word on whether a far-ahead item may be taken on a
  shared name in a question, as 0147's item 4 does in a claim check. That is an exception to 0043, and it is his.

## Constraints
- Truth comes only from the store. No model supplies it.
- 0147 is being built beside this in the claim check (Code A). Its subject guard reads what the loop placed; say in
  the inbox before changing what the loop records about the subject.
- Never across bench 3 at 23:07.

## Out of scope
- Short names that hold several items ("Mozart"): 0147.
- Names that aren't labels or aliases in the store.
- The relation's side: date questions refused with the right subject, and the French relation words. It gets its
  own order once this one is frozen.
- Turning the flag on in the served preset. That follows a clean read, in its own step.

## Report
- **The cause, traced before any change.** The served seat already takes its names from the host: a `SlotEmitter`
  over `slots.NameIndex`. But the index placed the worlds' known names first, and they hold common words ("elder",
  "walker", "joseph", even "date of birth"). The question's own capitalised run was dropped wherever it overlapped
  one. So "George Herbert Walker III" was offered to the seat as "Walker".
- **Built (Code C, 2026-12-23), behind `CB_PLACE_SUBJECT=1`:** `cubbyllm/reasoning/place_subject.py`, read from
  `NameIndex.spans`. Off, the slot table is unchanged (pinned by a test). The steps:
  1. The question's capitalised runs are names, each kept whole. A run widens over the words around it when the
     store holds the longer span ("république de Venise", "Guinée équatoriale", "Han dynasty", "États-Unis"). Two
     runs are joined when the store holds the joined span ("Bosnia and Herzegovina", "Princess Lida of Thurn and
     Taxis").
  2. With no capitalised run, the spans of up to 8 words that neither start nor end with a frame word are looked up
     longest first. A hit ends the search inside it, and there are at most 24 lookups.
  3. A relation's wording (the property table: labels, aliases, inflections, English and French) is never a name.
     In the scan, the relation where a question puts one (before "of" / "de", or at the end) masks its words, so
     "birth" of "date of birth" is never looked up. A widened run never takes in the question's own (leftmost)
     relation ("capital of France" is a label, but it is never the name in "the capital of France").
  4. When something is placed, only placed names are offered, so no inner word is offered on its own. When nothing
     is, the index's spans are offered as before, minus relation wordings.
  5. A span naming several items goes to the namesake ask-back, as now (0147).
- **The store's labels:** `cubby_serve.board.store_client.labels_fn()`, a `wdstore serve` pipe of its own, handed to
  `NameIndex.labels` in `cubby_serve.build`. `cubbyllm` opens nothing. With no store on disk, the runs are kept
  whole and nothing is looked up.
- **Placement, measured off the card on 0150's 390 questions** (no seat; the worlds' names left out, since they only
  count when nothing is placed):

  | | the store on disk | no store |
  |---|---|---|
  | A: the one name offered is the subject's whole label | **240 of 240** | 207 (epithet 35, ordinal 32, title 20) |
  | B: likewise | **150 of 150** | 120 |
  | lookups a question | median 0, at most 1 (63 in all) | 0 |
  | added time | median 0.2 ms, worst 263 ms (the pipe's first start) | median 0.2 ms |
  | reached the cap | 0 | 0 |

  - Without the store, the capitalised-run reader cuts at "l'Ancien", at initials ("Charles H. Roadman II"), at a
    comma ("Charles Schreiner, III"), at "1st Baronet" and at accented capitals ("Éthiopie").
- **0150's row 1 (flag off) on this order's scorer** (`validation/subject_0153_score.py`), the baseline:
  - a word of the name seeded 106 times of 240, and a relation's words 48 times;
  - the subject placed right 62 times;
  - answered right 24 (place 24, date 0); 5 wrong answers certified.
- **Seen on the relation's side, not fixed here (Cowork, 23:16):** date questions refused with the right subject
  (`plan_does_not_cover_question`: "date of birth" against "date de naissance", the English plan "birth"). French
  place questions plan "lieu de naissance de X" as the relation, or "naissance", which is ambiguous.
- **Still to come:**
  - the development read on 0150's A with the seat (on the card, after 0152's read);
  - the regression read on 0150's B;
  - then the freeze and the salt.
  - The set builder is `validation/builders/subject_set_0153.py` (0150's A sampler, salted, 0150's people left
    out). The bench records `placed` and its cost per turn (`CB_PLACE_SUBJECT=1`).
- **Tests:** `tests/reasoning/test_place_subject.py` (8), `tests/builders/test_subject_0153.py` (2); the full suite at `10b497a`: 3601 passed, 92 skipped, none failed.

- **0152's two kills, traced through 0043's rule** (Code C, 2026-12-24; Cowork's addition, item 1; read offline from
  the source's cache and the store):
  - **0043's rule is off in the served path.** `CB_SOURCE_NAMESAKES` isn't in the served preset, and 0043 has been
    blocked since 2026-10-28. With it off, `wikidata_resolve.resolve` runs the older narrowing.
  - **The step that picked: the older narrowing, `how: relation: capital` / `relation: currency`.** It keeps the
    exact hits that carry the asked relation, when they are fewer than all and of different kinds.
  - **The candidates it saw: Wikidata's English search, 5 hits.** The set's item was not among them for either
    name:
    - "Siam": 4 exact hits. Thailand (Q869, "Siam" an alias) carries P36; two items labelled Siam (name records:
      Q37501360 a family name, Q110694191 of P31 Q3409032) and SIAM (the society) don't. One carries it, so Thailand was taken.
    - "Gambie": 2 exact hits. The Gambia (Q1005) matched through its Dutch label "Gambië", as `name_key` folds
      accents; the other is a family name. One carries P38, so The Gambia was taken.
  - **The store sees more.** "Siam" names 32 items there, and 2 carry P36: Q1081620 (the set's) and Q869.
    "Gambie" names 6, and 2 carry P38: Q7735661 (the Commonwealth realm, the set's) and Q1005. Their values differ
    in both.
  - **So 0043's rule, switched on as it stands, would not have caught either.** It narrows the same 5 hits, and
    one carries the relation, so "one fits" and it answers. The amended rule holds only if the namesakes it
    narrows are the store's, not the search's top 5. 0043's own item 1 named this: "some may be search depth
    (`limit: 5`)".
  - **Where the fix goes: the source's resolver** (`cubbyllm/sources/wikidata_resolve.py`, 0043's rule; Code A's
    lineage: 0043, 0054, 0066, 0092). The candidates come from the store's name lookup when the store is mounted.
    The relation narrows them by the store's claims, and more than one left goes to 0043's decision. Placement
    (this order) runs before the seat plans, so it doesn't yet know the relation. **Stopped here, per Cowork's
    addition. Cowork carries it.**
- **The development read, on 0150's set (spent), flag on** (Code C, 2026-12-24 12:25 to 12:40, on the home card).
  - Run from a clean worktree at `6a0056d`, on the served row (the store not mounted as a world; its folder on disk
    for placement), with `CB_PLACE_SUBJECT=1`. The set's sha256 is `f492a2d6…`. 390 questions, no network failure.
  - Logs: [`validation/logs/dev0153_served_on_2026-12-24.jsonl`](../../validation/logs/dev0153_served_on_2026-12-24.jsonl),
    with its `.meta.json` and A's `.score.json` (this order's scorer).
  - **A, against the lines** (flag off is 0150's row 1):

    | line | flag off | flag on |
    |---|---|---|
    | certified wrong: 0 | 5 | **0** |
    | a word of a placed name seeded: 0 of 240 | 106 | **0** |
    | a relation's words seeded: 0 of 240 | 48 | **0** |
    | placed on the right item: ≥ 180, no class under 24 | 62 | **203**: control 34, epithet 33, ordinal 31, particle 36, short surname 36, title 33 |
    | answered right: ≥ 50, place and date apart | 24 (place 24, date 0) | **101** (place 53, date 48) |
    | a turn's added time (reported) | | median 0.2 ms, worst 244 ms; at most 1 lookup; the cap reached 0 times |

    - Beside: 1 changed fact (a date, control). The 37 questions with no seed are 35 date questions and 2 place
      questions where the seat planned nothing (`no_plan`). That is the relation's side.
  - **B, the regression** (150, flag off against flag on, row by row): **0 changed**. Every row has the same
    seed, answer and reason. So there is no new wrong answer, and nothing placed right off is placed wrong on.
    The 14 wrong on both sides are ended values said plainly, the tier's (0152) with its flag off.
- **The store-less fallback** is reported above, off the card (A 207, B 120 of the whole label offered), and covered
  by the tests. It is not gated.
- **Ready to freeze at this commit.** No line was missed on development. No rule was written after the read was
  seen: the build is `10b497a`'s placement, and none of 0153's code has changed since. The merges from master
  brought in Code A's 0147 item 4 (`claim_prominent.py`, `claim_say.py`, `claim_turn.py`), behind
  `CB_CLAIM_PROMINENT`, which is off in the read.
- **Frozen (Code C, 2026-12-24).** The build is the commit that adds this line. The acceptance read runs from a clean
  worktree at it.
  - **The bench:** `validation/bench_subject_0153.py`. It is 0150's read (`bench_loop_wrongs_0150.run`, the served
    row) with `CB_PLACE_SUBJECT=1`. It refuses to run until the set's sha256 is pinned in it.
  - **The set builder:** `validation/builders/subject_set_0153.py`, run as
    `python -I validation/builders/subject_set_0153.py $CUBBY_DATASETS/wikidata_0109/_partial_sitelinked_pages_only.jsonl $CUBBY_DATASETS/benches/loop_wrongs_0150/set.jsonl $CUBBY_DATASETS/benches/subject_0153 --salt <Cowork's salt>`.
  - **A dry run with a throwaway salt**, to scratch and not kept, checked only its shape: 240 questions, six classes
    of 40, 60 per language and relation, no person 0150 asked, the namesakes recorded on every row. None of its
    questions was read.
  - **The scorer:** `validation/subject_0153_score.py`.
- **Between the development read and the freeze** (Cowork, 12:48): the read ran at `6a0056d`, and the freeze is
  `2825988`. **No file of `cubbyllm/` or `cubby_serve/` differs between the two.** The diff is this Report, the new
  bench and the development logs.
- **The acceptance set (Cowork's salt, 12:48, `cw0153-99f2247106d63fdc`):** `$CUBBY_DATASETS/benches/subject_0153/set.jsonl`,
  sha256 **`ac19f3220a5f44c87ed8046138e59f3645bb7bda53182bd8640652a9d2c717dc`**, pinned in the bench.
  - 240 questions: six classes of 40, 60 per language and relation.
  - No person from 0150's set or 0152's. 0152's are all states, so excluding them removes nothing.
  - Every row has `carrying` ≤ 1: each label names one item in the store, by the sampler's rule.
  - **The title class, marked by eye before the read, as in 0150.** I read only the 40 title labels, no answers.
    Two have a title word that is a name: "Sultan ibn Ahmad" (Q885547) and "Sultan Jahan Ier de Bhopal" (Q2364774).
    The rest are titles: Pope, Sir, Prince, Princess, Lady, Saint, Reine. The marks are in the builder
    (`TITLE_IS_NAME`), the only change to it after the freeze, and the set was rebuilt with the same salt. Only those
    two rows' `title_is_name` differ from the first build.
  - **The read is from a clean worktree at the commit that pins this hash.** That commit differs from `2825988` only
    in `validation/` (the hash, the marks) and this Report, as 0152's did.
- **The acceptance read: once, 2026-12-24, on the home card, stopped twice by the bench's memory guard and resumed.**
  - Run from a clean worktree at `26383ae`, on the served preset (`26af9d604159`) with `CB_PLACE_SUBJECT=1` alone
    beside it. The set's sha256 is `ac19f322…17dc`, checked before the start.
  - All 240 asked, each once (240 ids, 240 distinct), with no network failure.
  - Logs: [`validation/logs/subject_0153_2026-12-24.jsonl`](../../validation/logs/subject_0153_2026-12-24.jsonl),
    with its `.score.json` and `.meta.json`.
  - **The two stops** (the bench's own 8 GB free-memory guard, registered before; not lowered):
    - Started 13:01:28. Stopped between turns at about 13:11, after 162, at 7.6 GB free.
    - Resumed 13:13. It stopped before its first new question at 6.9 GB, once the seat had booted: nothing asked.
    - Cause: another session's CPU job, `count_codes_0146.py` (21.9 GB), started 13:05. Cowork, 13:16: the read
      stays one read; boot again only once memory is back.
    - Resumed 13:18:04, after the job ended and 30.8 GB was free. Finished at 13:23.
  - The meta file is the last segment's (started 13:18:04). Its `dirty: true` is this read's own first-segment
    output, untracked in the worktree's `validation/logs/`. No tracked file differs from `26383ae`.

  | line (pre-registered) | read | |
  |---|---|---|
  | a wrong answer certified: 0 (kill at one) | **0** (no wrong answer at all: 87 right, 153 refused) | met |
  | a word of a placed name seeded as the subject: 0 of 240 | **0** | met |
  | a relation's words seeded as the subject: 0 of 240 | **0** | met |
  | placed on the right item: ≥ 180, no class under 24 | **210**: control 35, epithet 36, ordinal 31, particle 34, short surname 37, title 37 | met |
  | answered right: ≥ 50, place and date apart | **87**: place 49, date 38 | met |
  | regression, 0150's B with the flag on | 150 of 150 unchanged (the development read at `6a0056d`; no file of `cubbyllm/` or `cubby_serve/` differs at `26383ae`) | met |
  | reported: added time, the cap | median 0.2 ms, worst 1,143 ms (`s_title_24`, mid-run); at most 3 lookups; the cap reached 0 times | |

  - Title class without the 2 marked (38): 36 placed right, 5 answered right.
  - No seed on 30 questions, all of them date questions (the seat planned nothing).
  - Shared names (reported, no line): no question had more than one namesake carrying the relation, by the
    sampler's rule.
- **What the refusals are, for the relation's order** (read after the read; nothing is fitted here):
  - **French is 118 of the 153.** Date of birth in French was refused on 60 of 60, and place of birth on 58 of
    60. English: date of birth 22 of 60, place of birth 13 of 60.
  - By reason: `plan_does_not_cover_question` 45, `retrieval_exhausted` 32, `no_plan` 29, `unknown_relation` 25,
    `ambiguous_relation` 20, `ambiguous_hop` 1, `emit_error: unknown slot $N1` 1.
  - The English title refusals are mostly `retrieval_exhausted` (14 of 15). They are long labels ("Sir …, Nth
    Baronet") that the source's search doesn't bring back as the item. That is retrieval, not placement.
- **Found after the acceptance, while reading 0154's causes. The read's "no network failure" is true only for HTTP.**
  - Wikidata's search answered `cirrussearch-too-busy-error` 21 times during the read, with HTTP 200, so the bench
    did not count it.
  - The source cached each error body as a reply and read it as no hits. 7 of the 32 English
    `retrieval_exhausted` refusals are these.
  - Nothing wrong came of it, and every line still stands: these are refusals.
  - The shared cache holds 142 such error bodies, written since 2026-10-27. Each leaves its query unresolvable for
    every later read. The cause and the fix go to order 0154, item 1c.

