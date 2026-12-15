# 0138 — A grounded answer is spoken in the store's own wording
status: done (Cowork, 2026-12-14: accepted; the Off line on 0054's arm-C by construction and its pin) · review (Code B, 2026-12-14: every line met on the card; 40 verdicts the same, 0 wrong added, the two cut answers spoken whole) · in progress (Code B, 2026-12-14) · open (Code B, after 0132 step 3's host thought; small)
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

### Code B, 2026-12-14: built, read on the card; every line met
- **Commits:** `e17c939` (in progress), `53a602f` (the code, the tests, the read's script), this block's commit (the
  read's log; the read boots with 0135's check, below).
- **Files:** `cubbyllm/reasoning/store_wording.py` (new, WIRED: the rule), `cubbyllm/brain_reasoning.py` (the one
  call), `tests/reasoning/test_store_wording_0138.py`, `validation/exp_0138_wording.py`.
- **As built** (`CB_STORE_WORDING=1`, off by default, read at each turn): after the gate, when the answer is to be
  spoken, `task_answer` looks among the facts the walk held (the final relation, the one-hop tail) for one whose object
  equals the VM's string once case, spacing and punctuation are dropped. If exactly one such object exists and it
  differs from the VM's string, the object is spoken and the record keeps the VM's string as `vm_string`. Anything
  else (more than punctuation apart, two candidates, nothing spoken) is left as it was.
- **Where it acts:** only the brain's reasoning path (`brain_reasoning.task_answer`) speaks the VM's own string. The
  ask loop already speaks the fact's object and never imports this path, so **0054's arm-C records are the same on
  and off by construction**. A test pins it (`test_the_ask_loop_never_loads_the_changed_path`: importing ask,
  pipeline and skills in a fresh process loads neither module). They were not re-run.
- **Tests:** 10 (the two cut parentheses spoken whole, EN and FR; off unchanged; "The Hague" against "Hague" left
  alone; an answer already in the store's wording; an unspoken answer; the flag read at each call; the ask loop). The
  full suite: 3049 passed, 59 skipped (Code A's 5 lock-reading tests deselected while the card was held).
- **The read** ([log](../../validation/logs/wording_0138_read_2026-12-14.json); one boot an arm on the card, 0092's
  boot of the cubby preset with `--harness`; 40 turns, each from an empty conversation: the stack's 20 and the bare
  questions of 0135's 20 agreeing items, as 0137's read asked them):
  - **Off:** the stack's 20 the same on both arms, byte for byte; the 20 bare replies the same as 0137's read
    (before the change) 20 of 20, byte for byte, the two cut answers included.
  - **On:** the same verdicts on all 40 (34 refused, 6 right, both arms), **0 wrong added**, no flip. **Two replies
    change**, and each pair is equal under `normalize`:
    - p06: "Claudia (first name" becomes "Claudia (first name)";
    - p27: "Otto (last name" becomes "Otto (last name)".
  - **The two found:** spoken whole; the record keeps the VM's string for both.
  - **The kill** (a verdict that changes): not reached.
  - Turn time 4.70 s off, 4.68 s on (mean).
- **Found on the way:** the first boot was refused at the harness's preflight. `contradicting_context` was 2 of 3
  without 0135's check, the gap 0135 closed, because my script had cleared `CB_PREMISE_CHECK`. Both arms now boot with
  it on, as 0137's read did. None of the 40 states a premise, so it acts on no turn; the arms still differ only by
  this order's flag. The stack served behind the harness needs `CB_PREMISE_CHECK=1` to pass its preflight: worth
  knowing for any read that boots with `--harness`.
- **Not verified here:** how often the emitter cuts a literal beyond these two (out of scope; the order counts the
  cases on these 40: 2).

