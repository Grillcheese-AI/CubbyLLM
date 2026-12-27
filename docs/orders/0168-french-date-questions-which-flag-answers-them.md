# 0168 — French date and place questions: what answers them, flag by flag
status: in progress (Code A, 2026-12-26); taker: Code A; next: the probe, on the card after Code C (about 21:00)
written: 2026-12-26 by Cowork · follows: 0165 (its Verdict, carried) · hypothesis: none (a measurement for Nick's flag decisions)

## Why
0165's read of its 70 rows (14 wordings, 5 subjects each) answered very differently in 0162's two arms:
- **0162's served arm** (the served preset with `CB_EVENT_WORDINGS` and `CB_FIRST_ASK` on): 8 of the 10 French
  wordings answered 0 of 5 (40 rows refused; of the arm's 46 refusals, 24 were `plan_does_not_cover_question`). The 4
  English wordings answered alike in both arms.
- **0162's stage arm** (the same, with `CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT` and `CB_PLACE_RELATION` on): 6 of
  those 8 French wordings answered (for example "Quel était le lieu de naissance de X ?" 5 of 5, "Où X est-il né ?"
  5 of 5). "Quand est décédé X ?" and "Quelle date de naissance donnes-tu pour X ?" answered none in either arm.
- **Neither arm is what people get today.** The served preset runs with all of these flags off. So two things are
  not known: what the plain preset does with French date questions, and which flag carries the stage arm's answers.
- **What it brings:** Nick decides which flags people get. This order gives him, for French date and place
  questions, what each flag adds and what it costs, measured, on one set.

## Build (Code A)
0. **No build. One probe on 0165's spent set** (its 70 rows, a dev read, no line), on the card, under the lock, from
   a clean worktree of `code-a/0165-slot` at its last commit:
   - **the plain served preset** (every `CB_` flag off);
   - **0162's served arm** and **0162's stage arm**, as read at 17:13 (rerun, to see the read repeats);
   - **0162's served arm plus each stage flag alone:** `CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT`, `CB_PLACE_RELATION`;
   - **the plain preset plus `CB_PLACE_SUBJECT` and `CB_PLACE_RELATION`** (the two placement flags without 0162's).
   That is 7 configurations of 70 rows, about 60 min at 0164's pace.
1. **Report, for each configuration and each of the 14 wordings:** answered right, refused (by reason), certified
   wrong (truth: the store's value). Then, for each flag: which rows it turns from refused to answered, and any it
   turns from answered to refused or to wrong.
2. **Say for each flag** which order measured it, whether that order passed, and what its Verdict carried. Do not
   recommend turning a flag on: that is Nick's.

## Acceptance
- **Kill: a wrong answer certified, one, in any configuration,** reported with its row and flag. A kill stops the
  probe's conclusion for that flag; it does not stop the other configurations.
- No floors: this is a measurement. The read repeats if 0162's two arms give the 17:13 counts (served 24, stage 48
  right); if not, say how they differ before anything else.

## Constraints
- No code changes. The set is spent, so the probe fits nothing to it; nothing read here enters a later order's set.
- Truth comes only from the store.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
