# 0138 — A grounded answer is spoken in the store's own wording
status: in progress (Code B, 2026-12-14; 0132 step 3's host thought built, its read waiting for the card) · open (Code B, after 0132 step 3's host thought; small)
written: 2026-12-14 by Cowork, on Code B's finding in 0137 · approved: 2026-12-14 by Nick ("Yes, a small order") · hypothesis: none (a fix)

## Why
Spoken answers can lose a closing parenthesis: "Claudia (first name" and "Otto (last name" (0137's Report, Found 2;
older than 0137). The reply is the VM's own string, and the emitter can cut a literal short. The ground gate compares
that string with the store's fact through `planner.normalize`, which drops punctuation, so the cut string still
grounds and is spoken as it is.

- **What it brings:** a certified answer reads exactly as the fact it was checked against.
- **Over a conventional model:** a model's answer is its own text, with whatever slips it makes. Here the words
  spoken are the store's, once the check has matched them.
- **In plain words:** Cubby's answers stop coming out with a bracket or a letter missing.

## Build
1. **The wording:** once the ground gate matches the VM's string with a store fact's object, and the two differ only
   by what `normalize` drops (punctuation, case, spacing), the turn speaks the fact's object, the store's own wording.
   Any other difference is not this order's: the reply stays as today.
2. **The record** keeps both strings when they differ.
3. **The flag:** `CB_STORE_WORDING=1`, off by default. Off, every turn is what it is today.
4. **Tests** (fixtures, no network, EN and FR): the two cut parentheses spoken whole; a string that differs by more
   than punctuation left alone; the flag off.

## Acceptance (pre-registered)
- **Off:** 0054's arm-C records and the stack's 20 give the same replies, byte for byte.
- **On:** the same verdicts (right, wrong, refused) on every record, 0 wrong added. Every reply that changes is listed,
  and for each, the old and new strings are equal under `normalize`.
- **The two found:** "Claudia (first name)" and "Otto (last name)" are spoken whole.
- **Kill:** any verdict that changes.

## Constraints
- Rules in `CLAUDE.md` hold. Nothing served changes with the flag off.

## Out of scope
- How the emitter cuts literals (a later order if the cut is frequent; this one counts the cases).

## Report
<!-- the taker fills this in, one block a step, then sets status: review -->
