# 0115 — Plans in the base: TinyGSM through the VM, in the emitter's own step rows, in the continuation's mix
status: in progress (Code A, 2026-12-10; Nick, 2026-12-09: "ok lets open the other tasks too"; after 0114; Nick, 2026-12-10, "yes" to the share (plans 5% from math) and to TinyGSM's parts 1 and 2 if item 4's measure asks for them; Nick, 2026-12-10, "a" to the corrected share: `plans` takes `math`'s whole 5%, see item 3); taker: Code A
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes"; then "our emitter was already doing that I think") · hypothesis: H-E19 (its "data scale", which it left for the owner to reopen), H-E18

## Why
0109's step 9,071 still cannot add in its weights (two- and three-digit addition 0 of 50, as today's base): the
tokenizer makes most numbers one token, so the trunk never sees digits to carry. In CubbyLLM that is the VM's job,
and the emitter seat already does it: the host places every number as a slot, the emitter writes one step's program,
the VM runs it and the host writes the value back as an `$S` slot (`step_loop`, H-E19), k tries vote and the answer is
spoken only at m of k (0078). With S1's adapter on today's base that is **32 right, 0 wrong, 88 refused** on 0078's
80:200 dev split (top-1 0.467).

What the emitter lacks is planning: H-E19 found the 450M picks later steps poorly even with the state written back
(per step 0.55), and that 100K plans in an adapter did not change it. H-E19 left **data scale** to the owner (100K
was 0.8% of TinyGSM). The base's continuation (`more_A_stable_end.pt`, 17,665 steps to 25,025) is that scale: at 5% of
its 3.47B tokens, about 174M tokens of plans in the emitter's own format, so the base under the seat has seen the
seat's task millions of times. Nothing new is served: no new tags or protocol (Nick's tags were already the emitter's
loop), the same seat, the same VM, the same speak rule.
- **What it brings:** the base under the emitter has practised turning word problems into VM steps at scale, so the
  seat can plan better without a bigger model.
- **Over a conventional model:** the model never computes a number; it only proposes steps the VM runs and checks, and
  the plans it learns from are VM-verified, never a teacher model's sums.
- **In plain words:** Cubby gets much more practice at setting up the calculation, while the calculator still does
  the arithmetic.

## Build
1. `validation/builders/plans_0115.py`: `validation/sft/import_tinygsm.py`'s kept records (its five filters, MIT
   licence) -> slot form (`emitter_data.slot_record`) -> step rows (`step_loop.recut`): **each document one step row as
   the emitter is prompted at serve** (the question with its slots, the `So far:` lines, `Program:` and the block, or
   the stop), written through `shard_0109.write` (whole plans in the held-out tail by hash, `</s>` between documents).
   **Every value in a `So far:` line is one the real VM computed:** each plan runs in a persistent VM session, and a plan
   the VM does not agree with is dropped and counted. The eval questions stay out by import_tinygsm's 10-word rule,
   with GSM8K's dev and test added to its list (v12e val's 329, which 0078's dev splits come from, the program-first
   held-out 236, GSM8K test).
2. The shard `plans` into `token_cache_c3` (`validation/add_shards_0109.py`), read apart like the others.
3. **The share:** `plans` 5%, taken from `math` (15% -> 10%), so the 13 sources keep their 57% of Nick's last shares.
   **Corrected (Cowork, 2026-12-10, after Code A's note):** the continuation's notebook has `math` at 5%, not 15%, and
   the 13 sources at 62%. Nick picked option (a): `plans` 5% and `math` 0 (`plans` replaces `math`'s rows), so
   the 13 sources keep their 62%, and `entities`, `chat` and `convs` are unchanged.
   Nick's call: yes (2026-12-10); the lines below do not depend on it.
4. **Data:** TinyGSM's part 0 is local (696,830 rows -> 341,150 kept); its step rows' tokens are measured, not
   assumed. If 174M tokens is more than about 2 passes over part 0, parts 1 and 2 (about 211 MB each) bring it to about
   one: **the download waits for Nick's yes** (given 2026-12-10: "yes", to about 211 MB each, MIT licence); without it the shard is part 0 and its passes are reported.

## Acceptance (pre-registered; after the continuation, on the card, the real VM, 0078's dev read)
- **The shard:** every `So far:` value equals the VM's (0 disagreements kept); no eval question shares a 10-word run
  with a plan; the held-out plans whole and never trained; tokens and passes reported.
- **The seat on the new base:** S1's adapter as it is (trained on today's base, so a transfer, as talk_v3a's was in
  0109's read) through `exp_0078_dev_read.py`, k 8, m 7, on 80:200: **gate: at least 32 right and no more than 0
  wrong** (S1 on today's base); **kill: fewer right or any more wrong** (then the seat stays on today's base, and a
  retrain of S1 on the new base is the next question, not this order's).
- **The base alone:** the continued base with no adapter through the same loop (top-1 on 80:200), against S0's 0.158
  and S1's 0.467: reported, with H-E19's kill line kept (under 0.10: plans in the base taught the loop nothing).
- **Reported, not gated:** the 209 split; `--arm novm` (4-shot, no VM) on both bases; the continuation's own lines
  (0109's: the 13 sources' mix against 2.2265, copy, the shards); 0109's 100 arithmetic drills.

## Constraints
- Rules in `CLAUDE.md` hold. The serve path is unchanged; the speak rule stays frozen as 0078 set it.
- `unified`'s Wikidata statement ids (0109's Report) are a separate cleaning step; this order does not depend on it.
- The continuation itself (about 20 A100-hours, 260 units at the last rate) is Nick's call; this order prepares its
  data and its read.

## Out of scope
- New tags or a new routing protocol; CheezML in any shard (its records stay the host's receipts); retraining S1 on the
  new base; the school (gate B); the tokenizer.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
