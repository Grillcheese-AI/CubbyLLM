# 0165 — A wording the planner reads must not end in an unknown slot
status: in progress (Code A, 2026-12-26); taker: Code A; next: the cause, on the rows already read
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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
