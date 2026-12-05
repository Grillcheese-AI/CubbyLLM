# 0108 — A new base on a new MinGRU block (highway gates, a causal conv, a SiLU output gate), at the current base's tokens and recipe
status: in progress (Code B, 2026-12-05)
written: 2026-12-05 by Cowork (Nick: "I think we should retrain on the new arch first to test it", then "Train a full new base now", then "I want conv and the gate in": the highway gate on both sub-blocks and the SiLU output gate) · approved: 2026-12-05 by Nick · taker: Code B (Cowork's proposal: the code and the notebooks are CPU work, and Code B built the block; Cowork runs the notebooks) · hypothesis: H-D6 and H-D7 at full scale

## Why
0107 tests the highway gate (H-D6) on six small runs. Nick chose to test the new block where it counts: a full base of
today's shape, trained exactly as `base450m_cont` was, with the MinGRU layers' block as the only change. Every seat
would have to be retrained on a new base anyway, so the answer decides what the next seats are trained on.

**Today's base, the reference** (H-E5): d 1,024, 32 layers (21 MinGRU, 11 windowed attention, every third layer, a
512-token window), 4 heads of 256, the 128k byte-level BPE, 576M trainable parameters. Run 1: 21,103 steps, 2.77B
tokens, 16.8 h on an A100 at 46.4k tokens a second, held-out mix 2.3615, `copy` 1.20. Run 2 (the continuation): 24,414
steps, 4.80B tokens, 21.1 h at 63.7k tokens a second, held-out mix 2.2265, `copy` 1.155. Its metrics, every 250
steps, are in `base450m_metrics.jsonl` and the continuation's logs.

**The new block, on the 21 MinGRU layers only** (the attention layers are unchanged):
1. **A causal depthwise conv of width 4 on the mixer's value path:** v' = conv4(W_v·x), before the `tanh`, so each
   channel sees the last four tokens' values (Mamba and Griffin carry one for sharp local patterns). Its weights start
   as the identity (the current token's tap at 1, the others at 0), so a new layer starts as today's.
2. **The scan as today:** u = σ(W_g·x) ⊙ tanh(v'), a = 0.001 + 0.998 σ(W_d·x), h_t = a_t h_{t−1} + u_t.
3. **A SiLU output gate:** m = h ⊙ SiLU(W_s·x), from the scan design Nick shared on 2026-12-05.
4. **Highway gates in place of both pre-norms and residuals** (0107's `both`): y = o ⊙ m + (1 − o) ⊙ x with
   o = σ(W_o·x + b_o), then z = o' ⊙ SwiGLU(y) + (1 − o') ⊙ y with its own gate; b_o and b_o' start at −1.
   No norm is left in a MinGRU layer.

The mixer's input projections become one (d, 5d) linear (g, v, d, s, o); the fused MinGRU kernel takes g, v' and d as
today. The decode state grows by the conv's three past values a layer (21 × 3 × 1,024 numbers), still fixed in size.

**Three changes at once, said plainly:** a pass or a fail says what the block does together, not which piece did it.
0107's small runs, held behind this order, can split them afterwards if the answer is worth splitting.

- **What it brings:** a base whose recurrent layers see a short window sharply, gate their own output, and carry no
  norm, if it learns as well; and the base every next seat is trained on.
- **Over a conventional model:** the same bounded decode state as today (the conv adds three tokens a layer, not a
  cache that grows), with gates doing the work a transformer gives to norms.
- **In plain words:** train Cubby's foundation again with its main building block redesigned, the same way and on the
  same text as before, and see whether it comes out as good or better.

**The cost:** about 38 A100-hours in two Colab sessions, as last time (16.8 h and 21.1 h), plus the reads; the new
block may be somewhat slower a step. The stop rule below can end it after about 1B tokens if the block is clearly worse.

## Build
1. **The block** (`cubbyllm/model/backbone/mingru.py` and `hybrid.py`, on 0107's): `CB_CONV=0|4` and
   `CB_OUT_GATE=off|silu` beside `CB_HIGHWAY=off|mixer|both`, all off by default, written into the checkpoint's meta and
   read back by `export_base.py`; `step()` carries the conv's three past values. The SwiGLU width on the MinGRU layers
   is trimmed so the parameters stay within 1% of 576M; the trim is reported.
2. **`validation/train_base.py`** takes the three flags. This order's runs set `CB_HIGHWAY=both CB_CONV=4
   CB_OUT_GATE=silu`, and the MinGRU scan as today's base's runs used it (the fused kernel or the torch path: Code B
   finds which in their logs and says so).
3. **Fixed steps, not hours:** today's notebooks size the run by the hours left. These runs are fixed at today's base's
   steps, so the tokens and the schedule match: run 1 21,103 steps, run 2 24,414 steps, with today's batch (131,072
   tokens a step), learning rates (6e-4; the continuation re-warms to 3e-4 over 300 steps), warmup, decay share (0.2),
   weight decay, β2, sequence length, seed and data (the same caches, the same draw, the same held-out tails). Code B
   writes every value into the notebooks from today's base's logs and notebooks; nothing is tuned for the new block.
4. **The notebooks** (`notebooks/_build_base_hw.py` writes `base_hw_pretrain.ipynb` and `base_hw_continue.ipynb`):
   resumable from checkpoints on Drive, as today's; each prints the cache's manifest hash and, at every evaluation,
   the held-out mix beside today's base's value at the same step.
5. **The reads at the end** (Colab, torch): the held-out mix and its 13 sources, `copy`, BLiMP and bits a byte as 0100
   reads them, and the needle at 512 and 1,024 tokens; the same reads of `base450m_cont` where they are not logged.
   At home: `step()` per token on the CPU and the operations a layer launches, for both bases. grilly2's kernels for
   the conv and the gates, and the decode time on the card, are a later order.

## Acceptance (pre-registered)
- **Stop rule, in run 1:** at step 8,000 (about 1.05B tokens), if the held-out mix is more than 0.05 above today's
  base's at the same step, the run stops and the order reports.
- **After run 1** (2.77B tokens): held-out mix at most 2.3615 + 0.03 to go on to run 2; above, it stops (the block
  costs the base at this scale).
- **Gate, after run 2** (7.57B tokens): held-out mix within 0.03 of 2.2265 ("as good"), `copy` at most 1.255 (today's
  1.155 + 0.1), the needle in the window at 100% as today's. **Better:** the held-out mix at least 0.03 below 2.2265.
  **Kill:** more than 0.03 above.
- **Reported, not gated:** the per-source finals, BLiMP and bits a byte beside today's base and 0100's reference
  curve, the loss curves side by side, the gradient norms and spikes, training tokens a second, the CPU decode.
- **Tests:** all three flags off build today's model exactly (same weights at the same seed); with the flags on,
  `step()` token by token reproduces `forward()` (the conv's carried values included) and the decode state does not
  grow with the context; the conv at its initial weights gives the same output as no conv; the parameter count within
  1% of 576M; a checkpoint with the flags in its meta exports and reloads; the fixed-steps mode reproduces today's
  schedule on a ten-step run.

## Constraints
- Rules in `CLAUDE.md` hold. Nothing served changes: `base450m_cont` stays the served base, and every seat stays on
  it, until this order passes and the seats are retrained in orders of their own.
- **One block change.** Nothing else moves between the two bases; a value that cannot be matched is said in the
  report.
- Colab: Cowork runs both sessions in Nick's browser and says in the inbox the speed of the first hour before going on.

## Out of scope
- The seats on the new base (talk, programs, the read): their own orders, after this one.
- 0107's six small runs: held behind this order for Colab time (the block and its tests are shared).
- 0105's step 3 trainings: held until this order says which base the seats live on. 0105's step 2 measurement goes on.
- Upcycled experts (H-E25), grilly2's kernels for the conv and the gates, the expand and inner norm of the pasted
  design.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
