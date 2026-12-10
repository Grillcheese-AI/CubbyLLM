# 0115 — Plans in the base: TinyGSM through the VM, as tagged traces, in the continuation's mix
status: approved (Nick: "yes" to the plans shard for 0109's continuation; the tags are his); taker: Code A
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes"; "we should probably add tags like <route></route> and <vm_reply>") · hypothesis: H-E19 (its "data scale", which it left for the owner to reopen)

## Why
0109's step 9,071 still cannot add (Cowork's read on the card: two- and three-digit addition 0 of 50, the same as
today's base). The tokenizer makes most numbers one token (`882`, `1582`; `1223` is `1` + `223`), so the trunk never
sees digits to carry; that is not worth fixing in the weights, because in CubbyLLM the VM computes and the trunk plans.
H-E19 measured the planning: 100K TinyGSM plans in an adapter gave 5.5% on the program-first held-out (Gate A's kill);
the write-back format (the host runs each step in the VM and writes its value back) gave **22.9%** after 35 minutes
of adapter training (per-step 22% -> 55%). H-E19 left two things for the owner to reopen: a larger pupil, and **data
scale** (100K was 0.8% of TinyGSM). The base's continuation (`more_A_stable_end.pt`, 17,665 steps to 25,025) is that
scale: at 5% of its 3.47B tokens, about 174M tokens of plans, in the base itself rather than an adapter.

Nick's tags make the protocol part of the text: the trunk learns that a computation is routed to the VM, that the VM
answers, and that it reads the answer instead of making one.
- **What it brings:** the base learns, from millions of checked examples, to hand arithmetic to the VM step by step
  and to read back what the VM computed, so no seat needs a special adapter for it.
- **Over a conventional model:** a language model does arithmetic in its weights and is confidently wrong; here every
  number after the question is the VM's, and the trace shows which step went wrong.
- **In plain words:** Cubby learns to say "let me calculate that" and to use a calculator that cannot lie about its
  result, instead of guessing sums.

## The format (one plan a document)
The step loop's own content (`cubbyllm/reasoning/step_loop.py`: the question with the host's slots, one block a step,
the value written back as an `$S` slot), framed by the tags:

    Question: You split [N1: 308] dollars between [N2: 2] savings jars, then save [N3: 6] times as much. ...
    <route>vm</route>
    <plan>
    create s1 : quantity;   # step 1: $N1 / $N2
    assign s1 = $N1;
    div s1, $N2;
    </plan>
    <vm_reply>[S1: 154 = N1 / N2]</vm_reply>
    <plan>
    ...
    </plan>
    <vm_reply>[S2: 924 = S1 * N3]</vm_reply>
    <plan>return $S2;</plan>
    <vm_reply>[answer: 924]</vm_reply>
    Answer: 924

- **The reply is the host's, always.** At serve the host stops the trunk at `<vm_reply>`, runs the block, writes the
  reply and closes the tag; whatever the trunk would have written there is never read or shown.
- **No `<cheezml>` in the text** (Cowork's call on Nick's alternative): a CheezML record is a receipt the host writes from
  what ran (0064's rule), so a trunk trained on receipts would learn to write receipts. The record stays beside the turn
  as `records/cheez_arith.py` writes it today; the trace's replies are what the record certifies.

## Build
1. `validation/builders/plans_0115.py`: `validation/sft/import_tinygsm.py`'s kept records (its five filters, MIT
   licence) -> slot form (`emitter_data.slot_record`) -> steps (`step_loop.recut`) -> one tagged document each, written
   through `shard_0109.write` (whole plans in the held-out tail by hash, `</s>` between documents). **Every reply is a
   value the real VM computed:** each plan is run in a persistent VM session and a plan whose values disagree with the
   evaluator's is dropped and counted. The eval questions stay out by import_tinygsm's 10-word rule, with GSM8K's test
   added to its list (v12e val, the program-first held-out 236, GSM8K test).
2. The shard `plans` into `token_cache_c3` (`validation/add_shards_0109.py`), read apart like the others.
3. **The share:** `plans` 5%, taken from `math` (15% -> 10%), so the 13 sources keep their 57% of Nick's last shares.
   Nick's call; the order's lines do not depend on it.
4. **The host side:** `CB_VM_TAGS=1` (off by default) gives `step_loop` a second shape: the trace above in one stream,
   generation stopped at `<vm_reply>`, the VM's value written, the stream resumed; a refusal as in H-E15 (a copied
   literal, an unknown slot, a step the VM cannot run). Off: the loop as today, byte for byte (a test pins it).
5. **Data:** TinyGSM's part 0 is local (696,830 rows -> 341,150 kept, about 78M tokens in this format at an estimated
   230 tokens a plan; to be measured). 174M tokens is about 2.2 passes over it; parts 1 and 2 (about 211 MB each) bring it
   to about one pass. **The download waits for Nick's yes**; without it the shard is part 0 and its passes are
   reported.

## Acceptance (pre-registered)
- **The shard:** every reply equals the VM's value (0 disagreements kept); no eval question shares a 10-word run with
  a plan; the held-out plans are whole and never trained; tokens and passes reported.
- **The read** (after the continuation; the bare base, no adapter, greedy, through `CB_VM_TAGS=1` with the real VM, on
  H-E19's program-first held-out, 236 questions): **gate: correct at least 0.229** (the write-back adapter's, trained
  for exactly this); **kill: under 0.10**. Reported beside it: v12e val (329), the per-step value teacher-forced (the
  adapter's 0.549), the stop rate, refusals, and by plan length.
- **Routes only where they belong:** on 200 held chat prompts with no arithmetic (`exp_if_follow`'s held chats),
  `<route>` opened at most 2% of the time.
- **Reported, not gated:** the continuation's own lines (0109's: the 13 sources' mix against 2.2265, copy, the
  shards); the 100 arithmetic drills of 0109's read, asked plainly and through the loop.

## Constraints
- Rules in `CLAUDE.md` hold. The `<vm_reply>` content is never the trunk's at serve; no CheezML text in any shard.
- `unified`'s Wikidata statement ids (0109's Report) are a separate cleaning step; this order does not depend on it.
- The continuation itself (about 20 A100-hours, 260 units at the last rate) is Nick's call; this order prepares its
  data and the read.

## Out of scope
- The speak gate (H-E19's cross-check with the stand-in), the school (gate B), seats on the new base, the tokenizer.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
