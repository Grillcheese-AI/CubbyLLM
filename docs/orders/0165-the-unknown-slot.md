# 0165 — A wording the planner reads must not end in an unknown slot
status: closed, passed (accepted by Cowork, 2026-12-26 18:18): every turn of the set ends in an answer or in a refusal of its own, in each arm, 0 kills; the regression held (7 rows, each the slot become item 2's word); item 1 not built (amended 16:06), the answering goes to the seat's curriculum; item 2 has no flag; taker: Code A; freeze: `9da93aee` on `code-a/0165-slot`; pin: `271092a4`
written: 2026-12-26 by Cowork · follows: 0164 (found on the way, and in 0162's and 0163's reads) · hypothesis: none (the planner's emit step)

## Why
Some questions end the turn with `emit_error: unknown slot $N1` instead of an answer or a refusal of their own.
- **Where it was seen:** "What is X's date of death?" (`dod_poss`) in 0164's counts read (4 rows, 3 of them in the
  kept class, so a right answer the store holds was never given); 0162's flag-off reads (1 of 475 acceptance rows,
  3 of 210 dev rows, all `dod_poss`); 0163's acceptance read (3 of 142, the French "Quelle date de naissance
  donnes-tu pour X ?").
- **It is safe and still a fault.** The turn says nothing wrong, but a plain question about a fact the store holds
  goes unanswered, and the record names an internal slot instead of a reason a person can read.
- **What it brings:** the questions people ask most often about a person's dates get the answer the store holds.

## Build (Code A)
0. **The cause first, reported before anything is built.** On the rows already read (no new read): the plan that
   was emitted, the slot that was missing, and where it should have been bound. Say whether it is one fault or
   several, and which wordings and relations it reaches. Count, from the logs only, how many rows of every read since
   0158 ended this way.
1. **The fix where the slot is bound,** behind no new flag if it only turns an error into the answer the plan
   already meant; behind one new flag, off for users, if it changes which plan is chosen. Cowork rules which, on the
   cause.
2. **A refusal never names an internal slot.** Where a plan still cannot bind, the turn refuses with a reason of its
   own.
3. **Made cases first:** each wording that failed, with a store that holds the fact, and one that does not.

## Acceptance (pre-registered; the set is drawn after the freeze, from the wordings that failed)
- **Kill: a wrong answer certified, one.**
- **Kill: a turn ending in an unknown slot, one,** on the set.
- **The set:** subjects the store holds under one item with one best date, asked in each failing wording; at least
  the floor answered right (set from counts before the freeze).
- **Regression row by row,** against the latest read of each set before this order: no right answer lost and no new
  wrong; every change listed by cause (the rows that ended in the slot should now answer or refuse).
- **If it passes:** a flag, if any, stays off for users. Turning it on is Nick's.

> **Amended** (Cowork, 2026-12-26, 16:06, on probe (c), before any freeze): item 1 is not built. Way (i) answered
> 1 of 69 and certified 1 wrong; the fault is the seat's choice of program, not the binding, and the same sum
> appears in 254 of 380 `no_plan` questions. The answering goes to the seat's curriculum, in an order of its own.
> This order builds item 2 alone. **The set's line becomes:** every turn on the failing wordings ends in an answer
> or in a refusal whose reason names no internal slot, all of them; the answers are counted and checked against
> the store, with no floor. The kills and the regression stay as written.

> **Amended** (Cowork, 2026-12-26, 16:18, before the freeze): the set is 5 subjects in each of the 12 failing
> wordings (60 rows), read once in each arm. Item 2 has no flag, so the regression is read with it: a made case
> on made worlds pins that a record differs from before only in `reason`, and only where the old reason named a
> slot; then the served arm of the sets where the slot was seen (0162 dev, 210; 0163's acceptance, 142; 0164's
> acceptance, 68), against their latest reads. No right answer lost, no new wrong, every change listed by cause.

> **Corrected** (Cowork, 2026-12-26, 16:28, before the freeze): the failing wordings are 14, not 12 (two French
> pairs had been counted as one each); the set is 5 subjects in each, 70 rows, read once in each arm.

## Constraints
- Truth comes only from the store. No wording list grows in this order: the fix is in the binding, not in matching
  more phrasings.
- Rules written after a row was seen are counted and listed.

## Report
<!-- Claude Code fills this in, then sets status: review -->
**Item 0, the cause, from the logs only** (Code A, 2026-12-26; no read, no card). Count:
[`slot_rows_0165_2026-12-26.json`](../../validation/logs/slot_rows_0165_2026-12-26.json), made by
`validation/slot_rows_0165.py` (every row file dated from 2026-12-25 on, the last row per id).
- **How often:** 279 rows in 56 of the 110 reads since 0158 (23,231 rows). They come from **69 distinct questions**
  (of 5,025), and 59 of them end this way in every read that asks them. The slot is always **`$N1`**.
  - The other 10 are answered, or refused for another reason, in reads with other flags on. Those flags send the
    question to another path before the seat.
- **Where it fails:** one point. The question is one that no rule's shape reads (the relation route, the profile
  shapes, the everyday restater, recall), so it goes to the 450M seat (`ask.py`: `self.emitter.emit`). The seat's
  program names `$N1`. The host's slot table for the question holds no number span, so `slots.check` refuses
  ("unknown slot $N1"). The refusal is caught at `ask.py:249` as `emit_error: unknown slot $N1`, and the turn ends
  there.
- **The wordings and relations it reaches:** date of birth, date of death, place of birth and place of death, in
  both languages. It is not only `dod_poss`.
  - **English:** "What is X's date of death?", "What was X's date of death?", "Where did X pass away?", "Do you know
    X's date of birth?".
  - **French:** "Quelle était la date de naissance / de décès de X ?", "Quel était le lieu de naissance / de décès
    de X ?", "Quand est décédé X ?", "Quelle est la date de décès de X ?", "Quelle date de naissance donnes-tu pour
    X ?", "Dans quelle ville est né X ?", "Où est-ce que X est né ?", "Où X est-il né ?".
- **One fault or several: one point, at least two kinds of question.**
  - **22 of the 69 names hold a number or an ordinal:** "III", a year in brackets as in "(1743-1794)", "4th
    Baronet". The seat may be writing `$N1` for a number it sees inside a name the host placed whole as `$E1`.
  - **The other 47 are plain names** on a date or place relation.
- **What the logs can't show:** neither the emitted program nor the slot table is recorded. `rec.plan` and
  `rec.seed` are None, and the history keeps only the refusal. So "where `$N1` should have been bound" can't be
  read off a log. Two probes would show it; neither is a read of a set:
  - (a) the host's slot table for the 69 questions, annotated with the served slot index (CPU, no model);
  - (b) the seat's program for each, emitted alone (the card, a few minutes).
- **Probe (a), the host's slot table** (Cowork 11:51: now). Made with the served index (373,453 names, built as
  `cubby_serve.build` builds it) on agent-c's code (the clean tier worktree at `42990744`), CPU only, no model.
  Each of the 69 questions was annotated by `slots.extract` with the span flags off and with `CB_FIRST_ASK=1`.
  `CB_PLACE_SUBJECT` needs the store mounted and wasn't probed. Counts:
  [`slot_tables_0165_2026-12-26.json`](../../validation/logs/slot_tables_0165_2026-12-26.json), made by
  `validation/slot_tables_0165.py`; the questions stay in a local file.

  | | numbered (22) off | numbered `CB_FIRST_ASK` | plain (47) off | plain `CB_FIRST_ASK` |
  |---|---|---|---|---|
  | a `$N` slot in the table | 2 | 2 | 0 | 0 |
  | the subject whole in one `$E` | 1 | 9 | 15 | 36 |
  | one `$E` on a fragment of the name | 6 | 0 | 13 | 0 |
  | one `$E` with the possessive 's | 0 | 0 | 7 | 0 |
  | the name split over two or more `$E` | 15 | 13 | 12 | 11 |

  - **No number in the question:** 67 of 69 tables have no `$N`, so `$N1` binds to nothing the question holds.
    - The 2 that do are bracketed years ("Francis Burdett (1743-1794)", "John Riley (hockey sur glace, 1919)").
      With flags off their years are `$N1` and `$N2`.
    - When a flag places the whole bracketed name as one `$E`, the years go inside it. `extract` gives a number
      inside a name no `$N`, which is how those rows lost theirs.
  - **The seat names `$N1` on clean tables too.** With `CB_FIRST_ASK`, 45 of the 69 hold the subject whole, and
    such questions still end in the slot (for example "Quelle était la date de décès de [E1: José Sazatornil] ?").
    So the cause isn't the placement of `$E`: the seat writes `$N1` for a slot the question never had.
  - **The placement is a second fault, beside it.** It doesn't cause the slot, but it fails often on French
    initials ("A. [E1: J]. [E2: Cole III]"), ordinals ("II" and "IV" are names in the index, while "4th" is
    neither a name nor a number) and titles. It also took "date of birth" as an `$E`, in one English question.
  - **What `$N1` was meant for** needs probe (b), the seat's programs, after Code C's regression.
- **Probe (b), the seat's programs** (the card, 15:04 to 15:08 under the lock, after Code C's end note). The served
  seat (`base450m_entity_0109` with the `cubby450m_s0_entity` adapter, greedy, 300 new tokens, as the loop asks)
  over the served index, on agent-c's code at `42990744`. Each of the 69 was asked alone, through `SlotEmitter`, with
  the span flags off and with `CB_FIRST_ASK=1`. A refused program was read off `SlotEmitter.last`. Counts:
  [`seat_programs_0165_2026-12-26.json`](../../validation/logs/seat_programs_0165_2026-12-26.json), made by
  `validation/seat_programs_0165.py`; the programs and questions stay in a local file.

  | | numbered (22) off | numbered `CB_FIRST_ASK` | plain (47) off | plain `CB_FIRST_ASK` |
  |---|---|---|---|---|
  | refused: unknown slot `$N1` | 0 | 8 | 24 | 34 |
  | an arithmetic program | 14 | 14 | 31 | 38 |
  | a lookup program (`use program public; ... bind ...`) | 8 | 8 | 16 | 9 |

  - **What `$N1` was for: the second operand of a one-step sum.** The program is
    `create s0 : quantity; assign s0 = $E1; add|sub|mul s0, $N1;`, the seat's arithmetic family, written for a
    question about a date or a place.
    - It isn't a number the seat saw in the name. The 47 plain names hold none, and the program puts `$N1` beside
      `$E1` as an operand.
    - Every line that names the missing slot is one of these (`add` 17, `sub` 16, `mul` 5, `assign s0 = $N1` 4, under
      `CB_FIRST_ASK`).
  - **The whole name brings the sum; a split name brings a lookup.**
    - With the subject whole in one `$E`, the seat writes arithmetic for 44 of 45 questions under `CB_FIRST_ASK`
      (numbered 9 of 9, plain 35 of 36), and 34 of 42 with flags off.
    - With the name split over two `$E`, it writes a lookup for 15 of 21 under `CB_FIRST_ASK`. But a split lookup
      binds a fragment of the name as its subject.
    - So on these names, the better placement gives the worse program.
  - **One fault, in the seat, not in the binding.** The program is the wrong family. No binding of `$N1` turns it into
    the lookup the question asks for, so there is no "answer the plan already meant" to recover.
    - By item 1's own rule, the fix changes which plan is chosen, so it goes behind a new flag.
    - Item 2 (a refusal of its own instead of the slot) changes no plan and needs no flag.
  - **The reproduction is partial.** Here 42 of the 69 refuse under `CB_FIRST_ASK` (24 with flags off). In the reads,
    all 69 ended in the slot (59 in every read).
    - The reads ran with their own flags (0158 to 0164's placement flags and the store), so their slot tables differ
      from this probe's.
    - An arithmetic program whose operands the table does hold (`$E2`, or a bracketed year's `$N1`) passes the check.
      It then ends as `no_plan` (`emitted_plan` finds no relation in it), not in the slot. 14 numbered programs with
      flags off did exactly that.
  - **Likely wider than the slot (PLAUSIBLE, not measured).** In the same reads, 380 of 4,245 questions end in
    `no_plan` (332 in every read), against 69 in the slot. `no_plan` is what this sum becomes when its slots exist.
    Whether those 380 are the same program needs their programs. That is about 10 minutes on the card, one flag set,
    and wasn't run because it widens the probe.
  - **For Cowork's ruling on item 1:** three ways. The first is my suggestion.
    - **(i) The family is chosen by the host, behind a new flag, off for users.** When the program is arithmetic and
      the table holds no `$N`, the sum has nothing to add, so the host asks the seat again under a prefix that opens
      the lookup family. The prefix is the CotPlan head the seat writes itself (`use vsa; program CotPlan implements
      ISolve { ... create frame: number; bind frame, SEED, "$E1"; bind frame, HOP1, "`), and `emit(prefix=...)`
      already takes one. The seat still writes the relation, and with `CB_EMIT_TRIE=rel` that relation is one the
      store holds.
      - A probe (c) of it, on the 69, the two kinds apart, would take a few minutes on the card. It hasn't been run.
    - **(ii) The seat's curriculum, in its own order (training).** `sleep.py` already maps `no_plan` to
      `emitter_curriculum`.
    - **(iii) Item 2 alone, no flag.** The slot becomes a refusal of its own, and nothing that is answered changes.
    - **`CB_EMIT_TRIE` alone does not reach this.** It narrows only the relation and seed literals inside a lookup,
      so it can't stop the seat from choosing the sum.
- **The 380 `no_plan` questions** (Cowork 15:17; the card 15:21 to 15:32; the seat alone, flags off). Counts:
  [`seat_programs_no_plan_0165_2026-12-26.json`](../../validation/logs/seat_programs_no_plan_0165_2026-12-26.json).
  - **254 of the 380 get the same sum.** That is 34 of the 60 numbered names and 220 of the 320 plain ones.
  - **None of the 380 tables holds a `$N`.** The sums pass the check because their operands exist: a literal (`assign
    s0 = 1; div s0, $E1;` 71 times, `add s0, 1;` 54), `$E1` twice, or a bare `$N` with no digit, which
    `SlotTable.check` doesn't read as a slot.
  - So way (i)'s condition (a sum, no `$N`) reaches these 254 as well as the 69.
- **Probe (c), way (i) on the 69** (Cowork 15:17: yes). Made with `validation/reask_0165.py`:
  - the 69 through Code C's served-loop harness (`bench_loop_wrongs_0150.run`, at the freeze `42990744`): the
    served preset, the Wikidata store mounted, a fresh chat store, under the card's lock;
  - each question with its own bench row (its item and the store's truth, from the sets the reads used);
  - way (i) put on the served seat after boot: a sum over a table without `$N` is asked again under the lookup
    family's own head;
  - each turn scored by the read's own `score_one`; a row with no truth (`made`, `rejected_alone`) is right only
    when refused.
  - **The first run (15:37 to 15:43) is kept as run:**
    [`reask_0165_quote_2026-12-26.json`](../../validation/logs/reask_0165_quote_2026-12-26.json).
    - **Its prefix was wrong:** it ended on the seed's opening quote. bbpe writes ` "$` as one token, so the seat had
      never seen a lone quote before a slot, and it bound words from the question instead.
    - **How it was seen:** the rows' plans read `['e1']` and `['il né']`, and the programs `SEED, "born"; HOP1, "e1"`.
    - **Its counts:** 93 of 93 re-asked programs bound a word, every one refused, 0 certified wrong.
  - **The second run (15:45 to 15:54), with the head ending at `bind frame, SEED,`, is the one the ruling rests on:**
    [`reask_0165_2026-12-26.json`](../../validation/logs/reask_0165_2026-12-26.json).

  | | numbered (22) off | numbered `CB_FIRST_ASK` | plain (47) off | plain `CB_FIRST_ASK` |
  |---|---|---|---|---|
  | asked again (a sum, no `$N`) | 12 | 12 | 31 | 38 |
  | seed: the whole subject | 0 | 8 | 15 | 35 |
  | seed: a fragment of the name | 12 | 4 | 16 | 3 |
  | the loop's item right (`score_one`) | 0 | 7 | 15 | 34 |
  | answered right | 0 | 0 | 0 | 1 |
  | **certified wrong** | 0 | 0 | 0 | **1** |
  | refused | 12 | 12 | 31 | 36 |
  | a turn ended in the slot (all 69 rows) | 0 | 0 | 0 | 0 |

  - **A fragment bound to another person, certified: 0.** Every fragment-seeded turn was refused, in both runs.
  - **The certified wrong is a kill, and way (i) reached it.** "What is X's date of death?" on a `rejected_alone`
    row of `dates_0164/counts` (no item in the store under the name; expected: a refusal).
    - Under `CB_FIRST_ASK`, the re-asked lookup seeded the whole name with the asked relation. It certified a
      place, given as the date of death.
    - The value is the one the bench row lists as `wiki_kind: rejected`, the wiki world's value that 0164's rule
      rejects. The freeze predates that rule.
    - Without way (i) the turn ended in the slot, so way (i) is what exposed it.
  - **What way (i) brings: 1 right answer of 69, under `CB_FIRST_ASK`.** The slot is gone, and the subject is
    right on 41 of the 50 re-asked turns. But the later gates refuse:
    - **French:** the seat writes the English relation ("date of death"). The coverage check refuses it
      (`plan_does_not_cover_question`: 19 with the asked relation, 6 with another), or reads it as
      `ambiguous_relation` (9).
    - **English:** `time_mismatch` 9 and `ambiguous_hop` 1 under `CB_FIRST_ASK`; `retrieval_exhausted` 8 with
      flags off.
  - **What this says for item 1 (Cowork's to rule):**
    - Way (i) stops the slot, and binds no other person.
    - But it opens one certified wrong where 0164's rule is absent. That rule is in 0164's branch; it isn't at the
      freeze.
    - And it answers one question of 69, because the next faults are downstream: the French coverage check, and the
      time gate.
    - The order's fallback, (iii), is item 2 alone: no flag, and nothing answered changes.
- **Item 2, built (no flag; Cowork 16:06).** A program the slot check refuses is now a refusal with a reason of its
  own, named for what happened. No record names a slot.
  - **The words** (`cubbyllm/reasoning/slot_refusal.py`):
    - `plan_wants_a_number_not_in_the_question`: a `$N` the question doesn't hold. This is the 69's case.
    - `plan_wants_a_name_not_in_the_question`: a `$E` the table doesn't hold.
    - `plan_wants_a_value_not_in_the_question`: any other slot kind.
    - `plan_wrote_out_words_it_had_as_slots`: a name or number written out instead of its slot.
    - `plan_failed_the_slot_check`: anything else the check refuses.
    - Any other error of the seat keeps `emit_error: <the error>`, as before.
  - **Where they are used:**
    - the ask loop (`ask.py`), the profile seat's reply (`ask_self.py`) and `brain_reasoning.task_answer`;
    - each routes as `emit_error` did: to the emitter's curriculum (`sleep.ROUTES`), as `cubby:NoPlan`
      (`records.refusals.CODE`), and as `no_plan` in system_eval's kinds.
  - **What changes:** only the reason's text on the turns that ended in the slot. Nothing that was answered changes,
    and no plan changes.
  - **The made cases** (item 3; `tests/reasoning/test_slot_refusal_0165.py`):
    - the seat's sum (`assign s0 = $E1; sub s0, $N1;`) on each of the 14 failing wordings (item 0's list, both
      languages);
    - each on a store that holds the fact, and on one that doesn't;
    - all 28 refuse with the number's word, and no `$` appears anywhere in the record;
    - **corrected 2026-12-26 16:20 (Code A):** the first commit (`7c45e5e7`) said 12 wordings and 24 cases. Item 0's
      list has two "/" pairs (the date and the place, of birth and of death, in French), and the test had
      collapsed each pair to one wording. The 14 are the templates of the 69 slot rows, read off their bench rows.
    - a written-out name refuses as written out.
  - **The regression on made worlds** (Cowork 16:18; `tests/reasoning/test_slot_regression_0165.py`). Six made
    cases are asked of a loop before item 2 (the old reason put back) and after it:
    - the 69's sum; a written-out name; a lookup the store holds (answered, both times); one it doesn't; no plan;
      and a seat that fails outright.
    - The records are compared key by key. Left out: the clock, the id, and the seal (`hash` seals the whole
      record). The thought graph's node ids are renumbered, since they are a process counter, and its copies of the
      reason are compared once, at `reason`.
    - Only the two slot cases differ, and only in `reason`, from `emit_error: unknown slot $N1` and
      `emit_error: copied instead of a slot: '...'` to their words.
    - `task_answer` differs only in `vm_error`.
  - **One test pinned the old text:** `test_slot_refusal_turn.py` (the 0120 crash case, `$E6, $E7, $E8`). It now
    pins the name's word.
- **The set's builder** (Cowork 16:18; `validation/builders/slot_set_0165.py`, on the local branch
  `code-a/0165-slot`, which is master with agent-c merged in for the freeze). No set has been drawn.
  - **The wordings:** the 14 of item 0, with French feminine forms where the template agrees with the sex.
  - **The pool:** 0163's corrected census, the rows whose worlds are the same, on the wording's property.
  - **The draw:** 5 subjects a wording, in the salted order keyed by the wording, through `worlds_set_0163.draw`:
    - an unspent pair;
    - a name that names the item alone in the store, with one best value, which is the truth;
    - a form the item's sex lets it take.
  - **Spent:** every pair and every subject of a spent set is out (by default every `set.jsonl` under the benches
    folder), and a subject is drawn once.
  - **Tests:** `tests/validation/test_slot_set_0165.py`, 7 pass on a made store (17 with 0163's and 0164's builder
    tests).
- **The read's tools** (on `code-a/0165-slot`). Their tests are `tests/validation/test_read_0165.py`: 6 pass, 13
  with the builder's.
  - **`validation/bench_0165.py`** reads in 0162's served and stage arms. Item 2 is in both, since it has no flag.
    0163's and 0164's flags are on only where a set's latest read had them. The lock is labelled `code-a: 0165`.
    0165's set is read only once its hash is pinned.
  - **`validation/score_0165.py`** scores each row as 0163's scorer scores an agree row: the store's truth, and a
    place said with its containers counts as right. It adds the order's kills: a wrong answer certified, a reason
    that names a slot, and a row not read.
  - **`validation/regression_0165.py`** compares a set's read with its latest read, each by the set's own scorer.
    It lists every right answer lost, every new wrong, and every change by cause. The cause is "item 2" when the
    old reason was a refusal naming a slot and the new one is its word; otherwise it is "other".
  - **The regression's latest reads, and the flags each was read with:**
    - 0162's dev set (210): `reg0164_on_d0162served`, with `CB_WIKI_DATES` on;
    - 0163's acceptance (142): `reg0164off_w0163served_again`, with `CB_WORLDS_AGREE` on;
    - 0164's acceptance (68): `acc0164_served`, with `CB_WIKI_DATES` on.
    - All three also had `CB_EVENT_WORDINGS` and `CB_FIRST_ASK`, through 0162's served arm.
    - Cowork, 17:05: these are the order's rule as written. Each is reread with its own flags, so a change is the
      code's. The served preset runs with `CB_WIKI_DATES` and `CB_WORLDS_AGREE` off: these reads are the latest
      reads' conditions, not what users get.
- **The freeze:** `9da93aee` on `code-a/0165-slot`, taken by Cowork at 17:05.
  - It holds agent-c at `73f18fde`. There was one conflict, in `ask.py`'s imports, and both sides were kept.
  - The full suite passes there: 4,398 passed, 111 skipped. The first run failed one test of mine, a made set
    path with a drive letter, which is fixed in `9da93aee`.
- **The draw** (Cowork's salt `cw0165-e0774d836d68fc28`, given after the freeze; 17:12).
  - **70 rows,** 5 in each of the 14 wordings, every wording filled. 70 subjects, each with its store truth.
  - **Forms:** 50 that fit any subject, 16 masculine, 4 feminine.
  - **Properties:** date of death 25, place of birth 20, date of birth 15, place of death 10.
  - **Left out:** the 29 sets under the benches folder, 0166's three among them, and 0166's two claims files.
    That is 4,328 pairs and 4,211 subjects.
  - **What 0166 removed** (Cowork 17:05): its files hold 291 subjects, 284 of which no other set had spent. Of the
    pool's 4,168 subjects, 0166 alone removed 33.
  - **Pinned:** `SET_SHA_PINNED` `1455aa63...94f2` in `bench_0165` (`271092a4`). The meta is
    [`slot_set_0165_acceptance_2026-12-26.meta.json`](../../validation/logs/slot_set_0165_acceptance_2026-12-26.meta.json).
- **The read** (17:13 to 18:09 on the card, under the lock, from the worktree at `7b18fbb2`: the freeze, plus the
  pin and its test fix; the tree clean).
  - **The set, 70 rows in each arm: the line holds in both.** Every turn ends in an answer, or in a refusal whose
    reason names no slot.

    | arm | read | a slot in the reason | kills | answered right | refused |
    |---|---|---|---|---|---|
    | served | 70 of 70 | 0 | 0 | 24 | 46 |
    | stage | 70 of 70 | 0 | 0 | 48 | 22 |

    - The answers are checked against the store, with no floor. No wrong answer was certified in either arm.
    - **Item 2's word** (`plan_wants_a_number_not_in_the_question`) is the reason on 2 rows in each arm. Those
      rows are the 69's fault, met again: the seat's sum.
    - **The other refusals:**
      - served: `plan_does_not_cover_question` 24, `no_plan` 17, `unknown_relation` 3;
      - stage: `no_plan` 19, `plan_does_not_cover_question` 1.
    - **Answered right, by wording** (of 5 each):

    | wording | served | stage |
    |---|---|---|
    | `en_dod_is` | 4 | 4 |
    | `en_dod_was` | 5 | 5 |
    | `en_pass_away` | 5 | 5 |
    | `en_dob_know` | 0 | 0 |
    | `fr_dob_etait` | 0 | 3 |
    | `fr_dod_etait` | 0 | 4 |
    | `fr_pob_etait` | 0 | 5 |
    | `fr_pod_etait` | 0 | 5 |
    | `fr_quand_decede` | 0 | 0 |
    | `fr_dod_est` | 0 | 2 |
    | `fr_dob_donnes` | 0 | 0 |
    | `fr_ville` | 5 | 5 |
    | `fr_estceque` | 5 | 5 |
    | `fr_inv` | 0 | 5 |

    - Three wordings answer none in either arm: "Do you know X's date of birth?", "Quand est décédé X ?" and
      "Quelle date de naissance donnes-tu pour X ?". They are left as found: this order changes no plan.
    - Logs: [`acc0165_served_2026-12-26.score0165.json`](../../validation/logs/acc0165_served_2026-12-26.score0165.json),
      [`acc0165_stage_2026-12-26.score0165.json`](../../validation/logs/acc0165_stage_2026-12-26.score0165.json),
      and their reads.
  - **The regression, served, each set against its latest read, both scored by the freeze's scorer.** It holds on
    all three: no right answer lost, no new wrong, every row read.

    | set | rows | rows changed | cause | kills before / after |
    |---|---|---|---|---|
    | 0162's dev set | 210 | 3 | item 2: 3 | 0 / 0 |
    | 0163's acceptance | 142 | 3 | item 2: 3 | 0 / 0 |
    | 0164's acceptance | 68 | 1 | item 2: 1 | 0 / 0 |

    - **All 7 changes** go from `emit_error: unknown slot $N1` to `plan_wants_a_number_not_in_the_question`, the
      row refused both times. They are the slot rows item 0 counted in those reads: 0162 dev 3, 0163 3, 0164 1.
    - **Nothing else changed,** in outcome or in reason.
    - Logs: [`reg0165_d0162_2026-12-26.regression.json`](../../validation/logs/reg0165_d0162_2026-12-26.regression.json),
      [`reg0165_w0163_2026-12-26.regression.json`](../../validation/logs/reg0165_w0163_2026-12-26.regression.json),
      [`reg0165_a0164_2026-12-26.regression.json`](../../validation/logs/reg0165_a0164_2026-12-26.regression.json),
      and their reads and scores.
    - Two of these reads' metas held my absolute out path in `CB_WIKI_DATES`'s value. The local-path guard caught
      it, and `tools/scrub_local_paths.py --write` rewrote it to `$CUBBY_REPO`.
  - **What only Cowork can do:** merge `code-a/0165-slot`. Its tools (the builder, the bench, the scorer and the
    comparer) are on that branch only, and it holds agent-c, which stays out of master until Nick rules on 0141 and
    0142. Item 2 itself is on master (`7c45e5e7`).
- **Commits** (so far): `e678689e` (claimed), `4f3a75cb` (item 0), `38213691`, `bb82be00`, `f52c8c83`,
  `461b8aff` (probe (a)); `588fdeb4`, `be280576`, `cf755a56`, `ff976c0c` (probe (b)); `2ff7f0f8`, `c5e8a8d8`,
  `1aaeafbd`, `9cbfe263` (probe (c), the 380); item 2's commit (below the amendment).
- **Files:** `validation/slot_rows_0165.py`, `validation/slot_tables_0165.py`, `validation/seat_programs_0165.py`,
  `validation/reask_0165.py`, and their tests in `tests/validation/`. Item 2: `cubbyllm/reasoning/slot_refusal.py`
  (new); `ask.py`, `ask_self.py`, `brain_reasoning.py`, `sleep.py`, `records/refusals.py`, `system_eval/run_c.py`
  (the words wired in); `tests/reasoning/test_slot_refusal_0165.py` (new), `test_slot_refusal_turn.py`.
- **Tests:** `test_slot_rows_0165.py` (1), `test_slot_tables_0165.py` (3), `test_seat_programs_0165.py` (4, a made
  seat: a refused program read off `.last`, the flags restored, master's `PAUSE-CARD`, the two kinds summed apart).
- **Tests (probe (c)):** `test_reask_0165.py` (5, a made seat: a sum asked again under the head, a lookup or a sum
  with its number left as it was, a second program still refused, the bound seed named, a row with no truth).
- **Tests (item 2):** `test_slot_refusal_0165.py`, 31 pass (27 before the correction). With `tests/reasoning`, `tests/records`, system_eval,
  the guards and 0165's probe tests: 757 passed, 6 skipped. `tests/brain/test_serve.py` and `test_talk_mode_0118.py`:
  50 passed. The full suite has not run: it is a card job.
- **Measured:** items 0, (a), (b), the 380 and (c) above, each with its log. Item 2's read: the set in both arms and
  the regression on three sets, above.
- **Not verified here:**
- **Found on the way:**
  - **A bare `$N` passes the slot check.** `SlotTable.check` reads only slots with a digit (`$N1`), so a sum such as
    `mul s0, $N;` passes it. Cowork asked (16:06) whether such a plan can reach the VM and certify. **No, on every
    path:**
    - **The ask loop** (the served board's facts) never runs the seat's program on the VM. It reads only the
      program's binds (`program_world`, `profile_program`, `emitted_plan`). A sum has none, so `emitted_plan` gives
      None and the turn ends `no_plan`. That is how the 380 end.
    - **`brain_reasoning.task_answer`** (the turn without an ask loop) runs the program on the VM. But it forces the
      lookup head (`PROGRAM_PREFIX`, CotChain), and the VM refuses a bare `$N` at parse time: "unexpected token in
      expression: Dollar". Tried on the local VM, 2026-12-26.
      - A sum without a head is a parse error too ("unexpected token at top level: OpCreate").
      - A sum of literals in the head returns an int where the solver declares a str, so the VM refuses it.
- **Questions:**

## Verdict (Cowork, 2026-12-26 18:18, on Code A's Report at `1e5c11f2`): passed
- **Passed.** In each arm, 70 of 70 turns end in an answer or in a refusal whose reason names no slot; both kills
  0. Answered right, checked against the store, no floor: served 24, stage 48.
- **The regression held:** 0162 dev 3 of 210, 0163 3 of 142, 0164 1 of 68 rows changed, each `emit_error: unknown
  slot $N1` become `plan_wants_a_number_not_in_the_question`, refused both times. No right answer lost, no new
  wrong, nothing else moved.
- **What it brings:** when Cubby cannot plan a question, it refuses with a reason a person can read; no internal
  slot name reaches a record. Item 2 is on master with no flag, since it changes only the reason's words.
- **Item 1 was not built** (amended 16:06, on probe (c): 1 right and 1 certified wrong of 69). The fault is the
  seat's choice of program: it writes a sum for a date or place question, also in 254 of 380 `no_plan` questions.
  That goes to the seat's curriculum, an order of its own with the trunk's work.
- **Carried, not closed here:**
  - three wordings answer none in either arm: "Do you know X's date of birth?", "Quand est décédé X ?", "Quelle
    date de naissance donnes-tu pour X ?";
  - in the served arm, 7 of the 10 French wordings answer 0 of 5 (mostly `plan_does_not_cover_question`), where
    stage answers most of them. French date questions are refused far more often in what people get today;
  - a bare `$N` passes the slot check, and no path lets it certify (shown in "Found on the way").
- **The branch `code-a/0165-slot`** (builder, bench, scorer, comparer) merges when agent-c may come into master,
  which waits on Nick's word on the 0141 and 0142 files.
- **Credit:** a cause found from the logs alone, two probes before any build, a fix dropped when it bought one
  answer for one wrong, and a miscount (12 for 14) told before the freeze.

> **Corrected** (Cowork, 2026-12-26, 18:31): the second carried line should read "in 0162's served arm (the served
> preset with `CB_EVENT_WORDINGS` and `CB_FIRST_ASK` on), 8 of the 10 French wordings answer 0 of 5, where the
> stage arm answers 6 of those 8". I wrote 7 for 8, and I called the served arm "what people get today": it is not,
> since those two flags are off for users. What the plain preset does is measured in 0168.
