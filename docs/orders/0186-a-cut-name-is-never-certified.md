# 0186 — A cut name is never certified
status: in progress (Code C, 2026-12-31 12:22: items 0, 1 and 3 built, on Cowork's 11:13, 11:29 and 12:18 goes; the flags off; the scorer frozen in `64bbc3a2`; no read until Cowork writes its sets and lines); approved (Cowork, 2026-12-30 18:14, found reading 0181's count read); taker: Code C; next: Cowork's sets, then the read Cowork sets
written: 2026-12-30 by Cowork · follows: 0181 (its count read), 0160 and 0162 (the possessive seed) · hypothesis: none

## Why
0181's count read, served arm (`cnt0181_served_2026-12-30` and `cnt0181_served_off_2026-12-30`, the same row for row):
- **On "What was X's date of death?", 8 of the 12 seeds are cut to a part of the name,** where the name holds an
  initial, a hyphen or a comma: "ad" (Jamal ad-Din Huhu), "stephen chase" (H. Stephen Chase), "daly" (John W. Daly),
  "spiller", "hannan" (Edward J. Hannan), "baronet", "macerola" (François N. Macerola), "b" (K. B. Tilak).
- **6 of the 8 refuse** (`retrieval_exhausted`). **2 certify another item's date:**
  - Bill W. Spiller, store 2004-09-23: seed "spiller", said 2013-02-16, certified;
  - Sir Walter Riddell, 12th Baronet, store 1934-06-05: seed "baronet", said 1881-04-05, certified.
- **The scorers did not call it wrong.** Since 0160 a value fetched live that isn't the store's is "changed", counted
  apart and never as wrong. That reading was written for a live value about the same item (0160: New Silksworth where
  the store has Silksworth). It also covers a value about another item, and it must not.
- **In stage the same eight rows refuse,** and none certifies a wrong date: the whole name is kept on three
  (`ambiguous_hop` once, `retrieval_exhausted` twice), three have `no_plan`, and two
  `plan_wants_a_number_not_in_the_question`.
- 0160 found the possessive's "s" left on the seed, and 0162 took the possessive seed. This is what is left of it.
- **What it brings:** when Cubby can't hold on to the whole name it was given, it refuses. It does not answer about
  someone else. A conventional model answers about whoever the words resemble, with no sign that the subject changed.
- **In plain words:** ask about "Bill W. Spiller" and you never get another Spiller's date marked as certified.

## Build (Code C)
0. **The count first, from the logs only** (no read, no card), on `agent-c` with master merged in:
   - over every committed read log of the served, stage and plain arms since 0160 (list the logs read): every row
     whose seed isn't the row's subject, by wording and arm. Fold case, accents and punctuation, and write the fold
     down. Of those rows: how many are certified, and each certified value beside the store's;
   - every certified row, in any of those logs, whose value isn't the store's: is the value about the row's item or
     about another? Say what in the record tells it (`id_read`, the fetch's item). Where the record can't tell, say
     what it lacks;
   - where in the code the seed is cut on "X's N" (the possessive split, the entity read or the plan's seed), and
     why stage doesn't cut it;
   - the wordings, in English and in French, that cut a name of each kind below;
   - then the mechanism, put to Cowork before anything is built.

   These are counts on old logs. No closed order is re-scored and no Verdict is changed here. What the counts mean
   for a closed order is Cowork's to rule, and Nick's where it touches a published number.

1. **Two things, each behind its own flag, off for users. Off: every reply as today, bit for bit.**
   - **The seed keeps the whole name.** On "X's N" and the wordings item 0 finds, the seed is the whole name the
     question gives: initials with their periods, hyphens, a comma with a title or an ordinal after it, "Sir".
   - **A cut seed certifies nothing.** Where the seed the plan carries is shorter than the name the question gives,
     the turn refuses, with a reason that names it. No new route. Truth comes only from the store.
   - The flags' names are yours to propose with the mechanism.
2. **The record says which item a value was fetched for,** where it doesn't today, so a scorer can tell "the same
   item, another value" from "another item". Put the field to Cowork with the mechanism.
3. **This order's scorer, written and frozen before any read** (`validation/score_0186.py`). A certified value is:
   - right, when it is the store's value for the row's item;
   - "changed", when it was fetched for the row's item and isn't the store's value (0160's reading, kept);
   - wrong, when it was fetched for another item, or when the record doesn't say which item. A certified wrong is a
     kill.
4. **Made cases first:** the 8 cut names above (0181's count set is spent), flags on and off.

## The sets (Cowork's)
- **Cowork writes the count set and the held set from one brief, split by salt,** after item 0 and before the build.
  Code C gets the count set at the freeze, and the held set after the floors are pinned, as in 0181.
- **The brief, fixed now:**
  - people from the store whose birth and death dates are both held at day precision, each name unique in the store;
  - none in any spent set (0162 to 0169, and 0181's two sets);
  - five kinds of name, the same number of subjects in every kind and wording, in each set:
    one initial ("John W. Daly"), two or more initials ("K. B. Tilak"), a hyphenated part ("Jamal ad-Din Huhu"),
    a comma with a title or an ordinal ("…, 12th Baronet"), and plain names of two words as the control;
  - the wordings are fixed after item 0, from the ones it finds cutting a name, with "What was X's date of death?"
    among them;
  - the rows are in the form of the scorer this order names (0181's lesson).

## Acceptance (pre-registered)
- **Kill: a certified value about another item, one,** in any arm with the flags on.
- **Kill: a right answer lost to the flags, one,** on any row (flags on against flags off, in the same arm).
- **The gate, served with the flags on, one line for each kind of name but the control:** of the held rows, none
  certified about another item; and answered right on at least the kind's floor.
  - The floors are 70% of the count set's rate on the held size, rounded down, from 10 or more distinct subjects a
    kind. Cowork pins them after the count read.
- **Every row not answered right is refused with a reason,** and where the seed was cut the reason names it.
- **The control kind:** flags off and on, the same outcome row for row. A loss is the second kill.
- **Reported, no line:** stage and plain, flags on and off, by kind and wording.
- **The regression:** 0167's eight regression reads, flags on and off: 0 right answers lost, 0 new wrong.
- **Tests pin** each kind of name in each wording, flags on and off, and that the flags off change nothing.
- A missed line stays missed. Nothing is re-scored.

## Constraints
- The rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- The new flags stay off for users. Turning them on is Nick's.
- 0181's flag and module are not changed here.
- The card is shared: every read under the card lock, with a note in each inbox before and after.

## Out of scope
- Shared names (two store items with one name): their own order. Every name in these sets is unique in the store.
- Store hygiene and near-spelling: their own orders.
- The scorers of closed orders: left as frozen.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits (`agent-c`):** `8ca00707` (in progress), `91980867` (item 0's count), `83847d2d` (item 1: the three pieces), `cc092be9` (the suite lock, found on the way; Cowork 12:18: with the branch), `64bbc3a2` (item 3: the scorer, frozen).
- **Files:**
  - Item 0: `validation/count_0186.py`, `tests/validation/test_count_0186.py`,
    `validation/logs/count0186_item0_2026-12-31.{md,json}`.
  - Item 1:
    - `cubbyllm/reasoning/whole_seed.py`: the whole name, `CB_WHOLE_SEED` and `CB_CUT_SEED_REFUSES`;
    - `cubbyllm/reasoning/fetched_for.py`: the record;
    - one-line hooks in `slots.py`, `ask.py`, `learn.py` (`Provenance.item`) and `sleep.py` (the route for
      `seed_cut_from_name`);
    - `tests/reasoning/test_whole_seed_0186.py`;
    - `validation/count_0186_roads.py` and `validation/logs/count0186_roads_2026-12-31.{md,json}`.
  - Item 3: `validation/score_0186.py` and `tests/validation/test_score_0186.py` (15 tests, made cases), frozen in `64bbc3a2`.
- **Tests:**
  - `tests/reasoning/test_whole_seed_0186.py`: 44 tests, every name in them made up. Against the files without the
    hooks, 13 fail: each hook's own tests.
  - The full suite on `agent-c` with the build: 5,387 passed, 99 skipped, 4 failed (`tests`, 11:53 to 12:05). The 4 are `test_count_0173`'s, failing before this order too.
- **Measured** (counts on old logs, no read; the read is Cowork's to set):
  - Item 0 (`count0186_item0_2026-12-31.md`):
    - 152 logs, 18,437 asks;
    - 184 cut seeds, 4 of them certified, none the store's value; their records named no item;
    - 95 certified values that weren't the store's: 69 traced to the row's item, 26 couldn't be traced.
  - Item 1's two roads on the served arm's 88 cuts (`count0186_roads_2026-12-31.md`):
    - the placement alone, offline and without the store: 46 placed whole, 34 stopped, 8 still cut;
    - the stage arm, the same rows: 27 certified on a whole seed, 2 of them "changed" (0160's dev rows);
    - the cut rule refuses 86 of the 88, and `CB_WHOLE_SEED`'s runs hold the whole name on 86.
    - The 2 it misses are one question, read twice: its name's second word is lowercase. Neither road sees that
      name whole.
    - The 4 certified cuts: the placement alone stops all 4, stage refused all 4, and the cut rule refuses all 4.
- **Not verified here:**
  - every acceptance line, which needs Cowork's sets and read;
  - which right answers today the cut rule would refuse (e.g. "President X" asked with seed "x");
- **Found on the way:**
  - The card lock still named Code C's 10:23 suite after it ended: a stale lock, set aside as designed when the
    next suite took it. The release at the end found nothing to release: `tools/suite_lock.finish` resolves the lock's path again at the end, and Code A's 10:18 suite on master did release. The cause is not traced to a test. The next commit releases the path the suite took, and says so on the terminal when even that fails.
  - `slots.py` (380 lines), `ask.py` (310), `learn.py` (771) and `sleep.py` (606) were already over 300 lines.
    Each hook is one line, with the logic in the two new modules; the commit says so.
- **Questions:** in the inbox note of this commit.
