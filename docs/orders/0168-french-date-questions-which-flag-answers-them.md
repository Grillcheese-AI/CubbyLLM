# 0168 — French date and place questions: what answers them, flag by flag
status: closed as read (accepted by Cowork, 2026-12-26 20:49): no kill in any of the seven configurations, the read repeats row by row; with every flag off the preset answers 0 of 70, 0162's stage arm 48 of 70; for Nick's flag decisions; taker: Code A; branch commit: `3a7d177e` on `code-a/0165-slot`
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
**The probe** (19:25 to 20:42 on the card, under the lock, from the worktree of `code-a/0165-slot` at `3a7d177e`,
the tree clean; every read on the same served preset, `26af9d60`, each carrying only its configuration's flags).

- **Kill: none.** No configuration certified a wrong answer: 0 wrong, 0 kills in all seven. No flag turned a row
  from right to refused.
- **The read repeats.** 0162's two arms gave the 17:13 counts again: served 24 right, stage 48 right. They are the
  same row by row too: 0 of 70 rows differ from 17:13, in outcome or in reason.
- **Answered right, of 70:**

  | configuration | flags added to the preset | right | refused | wrong |
  |---|---|---|---|---|
  | `plain` | none | 0 | 70 | 0 |
  | `served` (0162's) | `CB_EVENT_WORDINGS`, `CB_FIRST_ASK` | 24 | 46 | 0 |
  | `stage` (0162's) | those two, `CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT`, `CB_PLACE_RELATION` | 48 | 22 | 0 |
  | `served_time` | served + `CB_STATEMENT_TIME` | 29 | 41 | 0 |
  | `served_subject` | served + `CB_PLACE_SUBJECT` | 24 | 46 | 0 |
  | `served_relation` | served + `CB_PLACE_RELATION` | 43 | 27 | 0 |
  | `plain_place` | `CB_PLACE_SUBJECT`, `CB_PLACE_RELATION` | 19 | 51 | 0 |

- **By wording** (answered right, of 5 each; no wording was answered wrong anywhere):

  | wording | plain | served | stage | served_time | served_subject | served_relation | plain_place |
  |---|---|---|---|---|---|---|---|
  | `en_dob_know` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | `en_dod_is` | 0 | 4 | 4 | 4 | 4 | 4 | 0 |
  | `en_dod_was` | 0 | 5 | 5 | 5 | 5 | 5 | 0 |
  | `en_pass_away` | 0 | 5 | 5 | 5 | 5 | 5 | 0 |
  | `fr_dob_donnes` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | `fr_dob_etait` | 0 | 0 | 3 | 0 | 0 | 3 | 3 |
  | `fr_dod_est` | 0 | 0 | 2 | 0 | 0 | 2 | 2 |
  | `fr_dod_etait` | 0 | 0 | 4 | 0 | 0 | 4 | 4 |
  | `fr_estceque` | 0 | 5 | 5 | 5 | 5 | 5 | 0 |
  | `fr_inv` | 0 | 0 | 5 | 5 | 0 | 0 | 0 |
  | `fr_pob_etait` | 0 | 0 | 5 | 0 | 0 | 5 | 5 |
  | `fr_pod_etait` | 0 | 0 | 5 | 0 | 0 | 5 | 5 |
  | `fr_quand_decede` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | `fr_ville` | 0 | 5 | 5 | 5 | 5 | 5 | 0 |

- **Refused, by reason** (the whole set; each wording's reasons are in the compare log):

  | configuration | `no_plan` | `plan_does_not_cover_question` | item 2's word | `unknown_relation` | other |
  |---|---|---|---|---|---|
  | `plain` | 26 | 33 | 4 | 1 | `retrieval_exhausted` 5, `ambiguous_relation` 1 |
  | `served` | 17 | 24 | 2 | 3 | |
  | `stage` | 19 | 1 | 2 | | |
  | `served_time` | 14 | 24 | 2 | 1 | |
  | `served_subject` | 23 | 20 | 2 | 1 | |
  | `served_relation` | 17 | 6 | 2 | 2 | |
  | `plain_place` | 31 | 16 | 3 | | `ambiguous_relation` 1 |

  Item 2's word is `plan_wants_a_number_not_in_the_question` (order 0165).

- **What each flag turns** (a configuration against the one it adds to; rows refused to right; none turned right to
  refused or to wrong):
  - **`CB_EVENT_WORDINGS` + `CB_FIRST_ASK`** (served over plain): 24 rows. These are the 4 English wordings that
    answer and "Est-ce que" and "Dans quelle ville": `en_dod_is` 4, `en_dod_was` 5, `en_pass_away` 5, `fr_estceque` 5,
    `fr_ville` 5. The probe does not split the two flags.
  - **`CB_STATEMENT_TIME`** (over served): 5 rows, all of `fr_inv` ("Où X est-il né / est-elle née ?").
  - **`CB_PLACE_SUBJECT`** (over served): 0 rows. It changes only the reasons of refused rows: `no_plan` 17 to 23,
    `plan_does_not_cover_question` 24 to 20, `unknown_relation` 3 to 1.
  - **`CB_PLACE_RELATION`** (over served): 19 rows: `fr_dob_etait` 3, `fr_dod_est` 2, `fr_dod_etait` 4,
    `fr_pob_etait` 5, `fr_pod_etait` 5.
  - **The two placement flags on the plain preset** (over plain): the same 19 rows, and no others. So these 19 need
    neither of 0162's flags.
  - **The three stage flags** (stage over served): 24 rows. They are exactly the 5 of `CB_STATEMENT_TIME` and the 19
    of `CB_PLACE_RELATION`, with no row in both. Each flag's rows add up, with none lost.
  - **None of the seven** answers "Do you know X's date of birth?", "Quelle date de naissance donnes-tu pour X ?" or
    "Quand est décédé X ?".
- **Each flag's orders** (item 2: which order measured it, whether it passed, what its Verdict carried, from the
  orders' status lines and Verdicts on `origin/agent-c`):
  - `CB_STATEMENT_TIME`: built in 0152 (closed as read, not passed, 2026-12-24); read again on the placed subject in
    0155 (passed; "the flag stays off until 0159 and the shared-name order are read, and Nick's yes"); its French "est
    né" reading in 0159 (passed, no kill; stays off until the shared-name order is read, and Nick's yes).
  - `CB_PLACE_SUBJECT`: built in 0153 (done, accepted 2026-12-24; off for users until Nick's yes); 0156 (killed on its
    own line: 1 wrong certified, the same row in the base arm); 0157 (not passed, one gate line, no kill); 0158
    (passed; both placement flags stay off until Nick's yes).
  - `CB_PLACE_RELATION`: built in 0154 (closed as read, not passed: one gate line, no kill; went to 0156); then with
    `CB_PLACE_SUBJECT` in 0156, 0157 and 0158 (as above).
  - `CB_EVENT_WORDINGS`: built in 0160 (read, not passed, no kill; stays off; the fixes went to 0162); read again in 0162.
  - `CB_FIRST_ASK`: built in 0162 (killed: one wrong answer certified in the served arm, every floor held; both 0162
    flags stay off; the fault went to 0163, whose `CB_WORLDS_AGREE` is off for users).
  - Every one of them is off in the served preset. This probe recommends none: turning a flag on is Nick's.
- **Commits:** `3a7d177e` on `code-a/0165-slot`: the probe's tools, `validation/probe_0168.py`, with its tests.
  On master: the reads and the compare log; this Report.
- **Files:** `validation/probe_0168.py` (163 lines) and `tests/validation/test_probe_0168.py` (4 tests), on the
  branch. Logs: [`probe0168_2026-12-26.compare.json`](../../validation/logs/probe0168_2026-12-26.compare.json) and
  the seven reads with their metas, `validation/logs/probe0168_2026-12-26_<configuration>.jsonl`.
- **Measured:** above. 70 rows, 5 subjects in each of 14 wordings, on a spent set: a small read, not a scale one.
- **Not verified here:**
  - `CB_PLACE_RELATION` alone on the plain preset: `plain_place` adds both placement flags. Over served,
    `CB_PLACE_SUBJECT` adds no answer.
  - `CB_EVENT_WORDINGS` and `CB_FIRST_ASK` apart.
  - Any wording or property outside 0165's 14.
- **Found on the way:**
  - With every flag off, the plain preset answers none of the 70, English included.
  - Its refusals are mostly `plan_does_not_cover_question` (33) and `no_plan` (26), with 5 `retrieval_exhausted`,
    a reason no flagged configuration gives.
- **Questions:** none.

## Verdict (Cowork, 2026-12-26 20:49, on Code A's Report at `9905afbd`): closed as read
- **Read, no line, no kill.** 70 rows of a spent set in seven configurations, 0 wrong in every one; 0162's two
  arms repeat the 17:13 read with 0 rows different.
- **The finding:** with every flag off, the preset answers none of the 70 date and place questions, English
  included. 0162's two flags give 24; `CB_PLACE_RELATION` gives 19 more (the "Quel(le) était / est la …"
  wordings), with or without 0162's flags; `CB_STATEMENT_TIME` gives 5 ("Où X est-il né ?"); `CB_PLACE_SUBJECT`
  gives none here. The stage arm's 48 are exactly their sum.
- **What it costs is not measured here:** 70 rows is small, and two of these flags' orders were killed on a wrong
  answer certified (0156 for the placement flags, 0162 for `CB_FIRST_ASK`). The decision is Nick's.
- **Carried:** three wordings answer in no configuration ("Do you know X's date of birth?", "Quand est décédé X ?",
  "Quelle date de naissance donnes-tu pour X ?"); `CB_PLACE_RELATION` alone and 0162's two flags apart, not read.
