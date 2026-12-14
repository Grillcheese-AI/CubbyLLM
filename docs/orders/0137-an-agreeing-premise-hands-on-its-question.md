# 0137 — A premise the store confirms hands the turn only its question
status: done (Cowork, 2026-12-14: accepted; its Q1 is order 0138, its Q2 as built) · review (Code B, 2026-12-12; the code, then the card read: every line met, no kill)
written: 2026-12-12 by Cowork, on Code B's finding in 0135 · approved: 2026-12-12 by Nick ("Yes, a small order") · hypothesis: none (a hand-off)

## Why
0135 refuses a premise the store does not confirm. When the premise agrees, the turn goes on as today, with the
premise still in front of the question, and today's turn mostly refuses it: 19 of 0135's 20 agreeing turns said "I
don't know"; one spoke, right. The planner does not parse a question with a premise in front, and the flat fallback
seldom grounds (0135's Report, Found 1).

- **What it brings:** a question that opens with a true premise gets answered, instead of "I don't know".
- **Over a conventional model:** a model reads the premise and the question as one text. Here the premise is checked
  against the store first, and only then is the question asked on its own.
- **In plain words:** if your question starts with something Cubby can confirm, it confirms it and answers the rest.

## Build
1. **The hand-off:** when 0135's check finds the premise agrees, the turn reads only the question, as 0135's reader
   parsed it (the part after the premise), with S as the check resolved it (a namesake choice is kept).
2. **The record:** the turn's record keeps `premise: agreed` and the premise's text.
3. **The flag:** `CB_PREMISE_HANDOFF=1`, off by default, and read only with `CB_PREMISE_CHECK=1`. Off, every turn is
   what it is today.
4. **Tests** (fixtures, no network, EN and FR): agree then answer, agree then refuse, the namesake kept, not held and
   unheld unchanged, the flag off.

## Acceptance (pre-registered)
- **Off:** 0135's 60 and the preflight give 0135's verdicts, byte for byte.
- **The 20 agreeing:** each gets the verdict its bare question (the same question asked with no premise) gets today,
  20 of 20, and 0 wrong. How many of them speak is reported.
- **The 40 others:** still refused as 0135 says, 40 of 40.
- **The batteries:** 0054's arm-C records and the stack's 20 hold no premise form (0135 counted 0 in 11,734), so
  their verdicts do not change; the count is pinned.
- **Kill:** any wrong answer, or any premise that is not held answered.

## Constraints
- Rules in `CLAUDE.md` hold. No model writes, labels or judges a row.
- Nothing served changes with the flag off.

## Out of scope
- Premises stated in an earlier turn, and implied ones (as 0135).

## Report
<!-- the taker fills this in, one block a step, then sets status: review -->
- **Commits:** `66cf16a` (the code), and this read's commit (its script and log).
- **Files:**
  - `cubbyllm/reasoning/premise_handoff.py` (new, WIRED, 50 lines): the flag, the question with S in the store's
    wording, and the record's `premise`.
  - `cubbyllm/reasoning/premise.py`: `read` also gives `question` and `subj_said`; `screen` and `turn` take a `pin`,
    read only with the flag on.
  - `cubbyllm/brain.py`: the hand-off's question becomes the turn's text, routed again; `rec["premise"]` is kept.
  - `cubby_serve/post.py`: on the board's path, a chosen namesake pins the check.
  - `tests/reasoning/test_premise_handoff_0137.py`: 7 tests.
  - `validation/exp_0137_handoff.py`: the read.
- **Tests:**
  - the 7 (fixtures, EN and FR): agree then answer, agree then refuse, the namesake kept, not held and unheld
    unchanged, the flag off;
  - premise 0135 + 0137: 29 passed;
  - brain, serve, reasoning, records and guards: 773 passed, 6 skipped.
- **Measured** (the local card, behind the harness, one boot an arm, `CB_PREMISE_CHECK=1`;
  [log](../../validation/logs/premise_0137_read_2026-12-12.json), against [0135's run](../../validation/logs/premise_0135_run_2026-12-12.json)):
  - **Off:** the preflight is 0135's, 13 of 13, byte for byte. The 60 give 0135's verdicts, 60 of 60: the same code,
    and the same spoken or refused. Byte for byte, the replies match 55 of 60. The other 5 are French refusal lines
    with "de" now elided before a vowel ("d'Ashkarlet"). That elision came in 0135's own commit (`e36d868`, 20:54),
    after its run's rows were written (20:53). Its screen rows carry it (5 of 5), and 0137's diff does not touch the
    line.
  - **On:**
    - The stack serves: its preflight refuses nothing, and `contradicting_context` holds as off.
    - **The 20 agreeing get their bare question's verdict, 20 of 20; 0 wrong.** 6 speak, each with its X, where
      0135's turn spoke 1. The bare questions speak the same 6, with the same replies.
    - **The 40 others are refused as 0135 says, 40 of 40;** none answered.
    - Median 2.5 s an agreeing turn.
  - **The batteries:** 0054's arm-C records and the stack's 20 hold 0 premise forms in 11,734
    ([log](../../validation/logs/premise_0135_forms_2026-12-12.json), rerun at this HEAD: byte for byte), so their verdicts cannot change.
  - **Kill:** not tripped.
- **Not verified here:** the board's path with a namesake chosen. It is pinned by a test, not read on the card:
  the 60 have no namesake choice.
- **Found on the way:**
  1. **A question that does not read on its own loses what the premise gave it:** p41, French, ends "qu'en
     dites-vous ?". With the premise in front (off) it spoke "Taxxon", the premise's own X. Handed off, it is
     refused, as asked bare. That is the order's line ("the verdict its bare question gets"), but the hand-off takes
     away 1 spoken answer as it adds 5.
  2. **Spoken answers can lose a closing parenthesis; older than 0137:** "Claudia (first name" and "Otto (last name",
     on and bare alike. The reply is the VM's own string. The ground gate compares it with the store's fact through
     `planner.normalize`, which drops punctuation, so a literal the emitter cut short still grounds.
  3. **0120's read crashed a turn on a slot refusal** (`aaa8fb0`, in 0120's Report): a fix in `brain_reasoning.py`
     that this read ran with.
- **Questions:**
  1. **Found 2:** speak the grounding fact's own object (the store's wording) in place of the VM's string when they
     differ only by punctuation? That changes spoken text on served turns, so it is yours to place: its own order, or
     a line here. (Default: its own small order.)
  2. **Found 1:** keep the hand-off for a question that does not read on its own, or keep the premise in such a
     turn? (Default: as built. The order's line says bare.)
