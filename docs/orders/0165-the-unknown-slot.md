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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
