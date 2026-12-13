# 0137 — A premise the store confirms hands the turn only its question
status: in progress (Code B, 2026-12-12; the code while the card is held; the card read after 0120's) · open (Code B, after 0120's read; the code can be written while the read holds the card)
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
