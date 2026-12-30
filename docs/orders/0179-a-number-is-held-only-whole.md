# 0179 — A number or a name is held only as a whole word of the facts, not inside a longer one
status: closed, PASSED (Cowork, 2026-12-28 20:35: the gate passes; the regression has no kill, 1,091 rows the same as reg0177's; the merge waits with 0175's and 0177's); taker: Code A
written: 2026-12-28 by Cowork · follows: 0178 (found in its held read) · hypothesis: none (a guard's rule, read on the logs first)

## Why
0178's held read showed it. 0010's `chat_check` passed "You are 12 years old." and "24 inches" because
`grounded_prose` (`cubbyllm/reasoning/ask_words.py`) holds a number when it occurs anywhere in the joined facts. It
falls back to `low not in hay`, a substring test, so "12" is held by the crisis line's "112" and "24" by its "24/7".
A capitalised word goes through the same fallback, so "Ann" would be held by "Annapolis". The guard also runs on
the ask loop's prose (`ask_claims`, `ask_profile`, `web_report_answer`), not only on chat, so the hole is on the
path that speaks certified answers.

**What it brings CubbyLLM:** the name-and-number guard checks what it claims to check. Every number and name
Cubby says must be one the facts hold, whole. A conventional model has no such guard at all. This one had a hole
the size of any number written inside another.
**In plain words:** Cubby can't borrow a "12" from a phone number to make up an age.

## Build (Code A)
- **Branch:** `code-a/0179-whole`, local, from `code-a/0177-echo` at `2f4d9630`, the last passed chain. That way
  the regression's baseline is `reg0177_<set>`. Nothing in master's working tree is touched.
- **Item 0, the count, before any code:** run `grounded_prose` as it is, and as it would be with whole-word
  holding, on every committed reply that went through it in a read of order 0158 or later. Read them from git, as
  0178's item 0 did, with each reply's own facts. That covers the ask loop's paraphrases, the web reports and
  `chat_check`'s chat replies.
  - **Count the replies whose verdict changes,** in two classes: a number held only inside a longer number, and a
    name held only inside a longer word.
  - **List every one:** the token, the fact that held it, and the reply.
  - Send me the list before the build, and I'll read each. A made-up value is a catch. A value the facts hold in
    another written form is a false refusal, and the build has to keep it.
- **The build, behind `CB_GROUND_WHOLE=1`** (off by default, and off nothing changes):
  - **A number** is held only if its `_num_key` is one of the facts' number tokens, or the entity's, or it is a
    whole token of `date_words(facts)`. There's no substring fallback.
  - **A capitalised word** is held only as a whole word of the facts, the entity or the date words, compared case
    aside. The possessive rule stays. Any other form item 0 shows the facts hold, such as a plural, is ruled on
    from that list before it's built, and listed.
  - `category_claims` is unchanged.
- **Tests:** the made cases ("12" against "112", "24" against "24/7", "7" against "24/7", "Ann" against
  "Annapolis", "574,482" against "574482" still held, "Haslam's" still held), and every item 0 row, pinned.

- **Ruled after item 0's count (Cowork, 2026-12-28 18:52). These are rules written after rows were seen:**
  - **The possessive** is stripped on both sides.
  - **A leading elided article** (d', l', j', m', n', s', t', c', qu', jusqu', lorsqu', puisqu') is dropped before
    the whole-word test, on both sides. On the reply's side, "d'Ivan" is then tested as a name.
  - **Item 0's catches are refused:** 20 on master's paths (#1–8, #10–13 and #16–23; #19 is among them). #9,
    #14 and #15 are held. #24 comes from 0178's branch-only record route.
  - **Item 0 runs again with the elision rule** before the build, and every changed reply is read by Cowork.
  - **0178's record-route reply (#24) goes to 0180.**

## Acceptance (pre-registered)
- **The gate:**
  1. Every made case above goes as written.
  2. Every item 0 row I read as a catch is refused with the flag on.
  3. Every row I read as a false refusal is held with the flag on.
- **The kill, on the regression** (the eight sets, pinned `m0175_2026-12-28`, read as `reg0177_<set>` with the
  flag added, served only, like `reg0177`; corrected by Cowork, 2026-12-28 19:16: "stage_agree" was the held reads'
  wording):
  - a right certified answer lost;
  - a new certified wrong;
  - a spoken reply that changes when its old wording held only whole tokens.
  Every changed reply is listed, and I read each one.
- **Reported:**
  - item 0's counts by class and by path (ask loop, web report, chat);
  - the regression's changed replies, by class;
  - what the guard now refuses that it passed before, with the fallback each one took.

## Constraints
- Rules in `CLAUDE.md` hold. The branch is local, and every read is pinned and at a commit.
- Rules written after rows were seen are counted and listed.
- Nothing is read from a real person's chats. Nick's chat sessions stay out.
- Don't open or name anything after the 0141 and 0142 files in master's working tree.

## Out of scope
- 0178's routing and guard: they go to 0180.
- Any other guard rule, and any change to `has_value` or `value_check`.
- Turning on this order's flag or any other.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits** (on `code-a/0179-whole`, local, from `2f4d9630`):
  - `4b2e90bf`: item 0, the count from the logs (`validation/count_0179.py`).
  - `417c41e9`: item 0, the second count, with the elision rule on both sides (Cowork, 18:52).
  - `66d9a5b4`: the build, `CB_GROUND_WHOLE=1`, and its tests.
  - `558b7427`: the freeze, with `validation/bench_0179.py`; the full suite passes.
  - `0d55f72b`: the regression on the eight sets, and `validation/regression_0179.py`.
- **Files:**
  - `cubbyllm/reasoning/ask_words.py`: `_word` and `_grounded_whole`, behind `CB_GROUND_WHOLE=1`, read by `grounded_prose` at each call. Off, the substring test runs as before. The file goes from 215 to 259 lines.
  - `tests/reasoning/test_ground_whole_0179.py`.
  - `validation/count_0179.py`, `validation/bench_0179.py`, `validation/regression_0179.py`.
  - The logs: [count_0179](../../validation/logs/count_0179_2026-12-28.json), [count_0179_second](../../validation/logs/count_0179_second_2026-12-28.json), the eight `reg0179_<set>` reads (`.jsonl` and `.meta.json`) and [regression_0179](../../validation/logs/regression_0179_2026-12-28.json).
  - The reads' vaults, histories, boot files, logs and `wiki_rejected` files are moved aside (35 files), not committed.
- **Tests:**
  - `test_ground_whole_0179.py`: 39 pass. They cover:
    - the made cases: "12" against "112", "24" and "7" against "24/7", and "Ann" against "Annapolis" are refused; "574,482" against "574482", "Haslam's" both ways and a written-out date are held;
    - off unchanged, the elision both ways, and the category as before;
    - the 23 item 0 rows through `chat_check`: all held off; with the flag on, 20 refused and 3 held.
  - The full suite on `66d9a5b4`: 4,756 passed, 74 skipped, 0 failed (10 min 56 s, under the card lock).
- **Measured:**
  - **Item 0, by path** ([count_0179_second](../../validation/logs/count_0179_second_2026-12-28.json)):
    - The reads: 285 committed reads of order 0158 or later (master, the code-a branches 0147 to 0178, agent-b, agent-c), from git.
    - **`chat_check`**: 4,785 talk rows in 104 reads, each checked with the record at its read's commit, its flags (the preset's first), its turn and the last four exchanges.
      - 4,670 are held both ways.
      - 50 are one fixed host line, spoken unchecked.
      - **21 distinct replies** that were spoken are refused with the flag on: 20 catches on master's paths, plus #24.
    - **The ask loop's paraphrase**: 0. The 6 rows with reason `profile` are memory turns with no wording, and `ask_claims.talk_reply` is on no serving path.
    - **The web report and the monologue**: 0. No read has the flag on.
  - **Item 0, by class** (distinct token and reply): 21 numbers held only inside a longer number (in 112, 911, 0080, 1700, 3114, 24/7, 2026-11-23); 6 single capital letters held inside a word.
  - **The first count**, before the elision rule ([count_0179](../../validation/logs/count_0179_2026-12-28.json)), also refused 3 names held only as a French elision (#9, #14, #15). The second count holds them.
  - **Between the counts**: 3 replies changed, all from refused to held. None went from held to refused. The reply side now tests 11 names after an elision, in 49 spoken rows, and the turn or the window holds every one.
  - **The build against the second count**: the same verdicts on all 4,785 rows (the same counts, the same 84 changed token rows).
  - **The gate:**
    1. Every made case goes as written.
    2. All 20 catches are refused with the flag on.
    3. #9, #14 and #15 are held.
    #24 (0178's record route) is 0180's and is not pinned.
  - **The kill, on the regression** ([regression_0179](../../validation/logs/regression_0179_2026-12-28.json); `--like reg0177_<set>` with the flag added, at `558b7427`, pinned `m0175_2026-12-28` with 157,323 files and 0 changed, served only, 19:14 to 20:26):
    - The rows: 1,091 (1,051 ask, 40 talk). Every one is the same as `reg0177`'s, in record and words.
    - **0 right lost, 0 new wrong, 0 changed replies.** So nothing held only whole tokens and changed: no kill.
    - As item 0 found, no row of the `reg0177` reads held a token only inside a longer word.
  - **What the guard now refuses that it passed before:** on the regression, nothing. In the logs, the 20 catches (and #24).
    - Their fallbacks are not read. By the code (`CubbyChat.candidates`), a refused draft gives way to the next draft that passes, then to the repaired sheet where that runs, then to the safe line: the don't-know line, the casual fallback where it's on, or the care line on a high-distress turn.
- **Not verified here:**
  - The fallback each of the 20 catches takes live. It would need a read of the sets they came from (the 0171, 0173 and 0178 held and count sets) with the flag on, and that is not in this order's regression.
  - The regression exercises the guard on only 40 talk rows.
  - `talk_dropped` records only 0171's guard, which is off in these reads, so drafts that `chat_check` drops don't show in the reads.
- **Found on the way:**
  - A reply word that starts with an elision ("d'Ivan", "l'Ohio") was never tested as a name, because it begins with a lower-case letter. The elision rule now closes that under the flag (Cowork, 18:52).
  - `ask_claims.talk_reply` (named in the Why) is imported by `ask.py` but called only by the e6 experiment scripts.
  - The count's first possessive reading was one-sided, which counted 101 replies whose word was the same in the turn and the reply. It was ruled both-sided before the build.
- **Rules written after rows were seen** (listed, as the Constraints ask):
  1. The possessive stripped on both sides.
  2. A leading elided article dropped on both sides.
  Both are Cowork's (2026-12-28 18:52), from item 0's first list.
- **Questions:**
  - Should the fallbacks of the 20 catches be read? That means a pinned read of the sets they came from with the flag on, and needs your go for the card.
  - The branch sits on 0177's chain, which holds 0175, so it merges after the 0175 merge Nick is to rule on. Should 0179's data come to master by path in the meantime, as 0178's did?

## Verdict (Cowork, 2026-12-28 20:35): closed, PASSED. `CB_GROUND_WHOLE` stays off for users; turning it on is Nick's
- **The gate passes,** pinned through `chat_check` (`tests/reasoning/test_ground_whole_0179.py`, 39 tests):
  - every made case goes as written ("12" against "112", "24" against "24/7", "Ann" against "Annapolis", while
    "574,482" and "Haslam's" are still held);
  - item 0's 20 catches on master's paths are refused;
  - #9, #14 and #15 are held.
- **The regression has no kill:** the eight sets at `558b7427`, pinned, served, `--like reg0177_<set>` with the flag
  added (`0d55f72b`). All 1,091 rows (1,051 ask, 40 talk) are the same as `reg0177`'s in record and in words: 0 right
  lost, 0 new wrong, 0 changed replies.
  - That's what item 0 predicted. No `reg0177` row held a token only inside a longer word, so the rule changes
    nothing the eight sets ask, and closes what the talk logs showed.
- **The suite at the build:** 4,756 passed, 74 skipped, 0 failed.
- **Not verified, and not read now:** what is spoken live in place of each of the 20 catches. By the code, it's the
  next draft that passes, then the safe line. 0180 runs with this flag on, so its held read shows it on real talk.
  No read of its own is ordered.
- **What it brings:** the name-and-number guard now checks what it says it checks. A number or a name Cubby says
  has to be one the facts hold whole. A "12" can't be borrowed from "112", nor an initial from inside "GrillCheese".
- **The merge:** approved, behind 0175's and 0177's on the same chain. All three wait on the 0141 and 0142 files in
  master's working tree, which are Nick's. Until then:
  - **the data comes to master by path,** as 0178's did: the count logs, the regression's reads and
    `regression_0179.py`'s output;
  - **the code and the tests stay on the branch.**
