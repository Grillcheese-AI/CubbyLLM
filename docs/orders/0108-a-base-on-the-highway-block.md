# 0108 — A new base on the highway block, at the current base's tokens and recipe
status: in progress (Code B, 2026-12-05)
written: 2026-12-05 by Cowork (Nick: "I think we should retrain on the new arch first to test it", then "Train a full new base now") · approved: 2026-12-05 by Nick · taker: Code B (Cowork's proposal: the code and the notebooks are CPU work, and Code B built the block; Cowork runs the notebooks) · hypothesis: H-D6 at full scale

## Why
0107 tests the highway gate (H-D6) on six small runs. Nick chose to test it where it counts: a full base of today's
shape, trained exactly as `base450m_cont` was, with the gate as the only change. Every seat would have to be retrained
on a new base anyway, so the answer decides what the next seats are trained on.

**Today's base, the reference** (H-E5): d 1,024, 32 layers (21 MinGRU, 11 windowed attention, every third layer, a
512-token window), 4 heads of 256, the 128k byte-level BPE, 576M trainable parameters. Run 1: 21,103 steps, 2.77B
tokens, 16.8 h on an A100 at 46.4k tokens a second, held-out mix 2.3615, `copy` 1.20. Run 2 (the continuation): 24,414
steps, 4.80B tokens, 21.1 h at 63.7k tokens a second, held-out mix 2.2265, `copy` 1.155. Its metrics, every 250
steps, are in `base450m_metrics.jsonl` and the continuation's logs.

**The one change:** `highway=mixer` on the 21 MinGRU layers (0107's block): the mixer's pre-norm and residual give way
to o = σ(W_o·x + b_o), y = o ⊙ mixer(x) + (1 − o) ⊙ x; SwiGLU keeps its norm, and the attention layers are unchanged.
That is the "RMSNorm + MinGRU-highway + WindowedAttn" shape Nick brought with the task-experts idea (H-E25). Other new
pieces (the 4-token causal conv, the gate on both sub-blocks, upcycled experts) stay out, so the result says what the
gate does.

- **What it brings:** a base with fewer steps a layer at decode (0107 on the CPU: 37 to 31 operations a MinGRU layer),
  if it learns as well, and the base every next seat is trained on.
- **Over a conventional model:** the same bounded decode state as today, with one wide projection doing the work of a
  norm and a residual.
- **In plain words:** train Cubby's foundation again with one part redesigned, the same way and on the same text as
  before, and see whether it comes out as good or better.

**The cost:** about 38 A100-hours in two Colab sessions, as last time (16.8 h and 21.1 h), plus the reads. The stop
rule below can end it after about 1B tokens if the gate is clearly worse.

## Build
1. **`validation/train_base.py`:** `CB_HIGHWAY=off|mixer|both` (0107's block), default `off`, written into the
   checkpoint's meta and read back by `export_base.py`; the SwiGLU trim that keeps the parameters within 1% of 576M;
   the fused MinGRU kernel (`CB_MINGRU_TRITON=1`) as both runs of today's base used or, if they did not, the same scan
   they used (Code B finds which in their logs and says so).
2. **Fixed steps, not hours:** today's notebooks size the run by the hours left. These runs are fixed at today's base's
   steps, so the tokens and the schedule match: run 1 21,103 steps, run 2 24,414 steps, with today's batch (131,072
   tokens a step), learning rates (6e-4; the continuation re-warms to 3e-4 over 300 steps), warmup, decay share (0.2),
   weight decay, β2, sequence length, seed and data (the same caches, the same draw, the same held-out tails). Code B
   writes every value into the notebooks from today's base's logs and notebooks; nothing is tuned for the new block.
3. **The notebooks** (`notebooks/_build_base_hw.py` writes `base_hw_pretrain.ipynb` and `base_hw_continue.ipynb`):
   resumable from checkpoints on Drive, as today's; each prints the cache's manifest hash and, at every evaluation,
   the held-out mix beside today's base's value at the same step.
4. **The reads at the end** (Colab, torch): the held-out mix and its 13 sources, `copy`, BLiMP and bits a byte as 0100
   reads them, and the needle at 512 and 1,024 tokens; the same reads of `base450m_cont` where they are not logged.
   At home: `step()` per token on the CPU and the operations a layer launches, for both bases. grilly2's kernel for
   the gate, and the decode time on the card, are a later order.

## Acceptance (pre-registered)
- **Stop rule, in run 1:** at step 8,000 (about 1.05B tokens), if the held-out mix is more than 0.05 above today's
  base's at the same step, the run stops and the order reports.
- **After run 1** (2.77B tokens): held-out mix at most 2.3615 + 0.03 to go on to run 2; above, it stops (the gate
  costs the base at this scale).
- **Gate, after run 2** (7.57B tokens): held-out mix within 0.03 of 2.2265 ("as good"), `copy` at most 1.255 (today's
  1.155 + 0.1), the needle in the window at 100% as today's. **Better:** the held-out mix at least 0.03 below 2.2265.
  **Kill:** more than 0.03 above.
- **Reported, not gated:** the per-source finals, BLiMP and bits a byte beside today's base and 0100's reference
  curve, the loss curves side by side, the gradient norms and spikes, training tokens a second, the CPU decode.
- **Tests:** `CB_HIGHWAY=off` in `train_base.py` builds today's model exactly (same weights at the same seed); the
  parameter count with `mixer` within 1% of 576M; a checkpoint with `highway` in its meta exports and reloads; the
  fixed-steps mode reproduces today's schedule on a ten-step run.

## Constraints
- Rules in `CLAUDE.md` hold. Nothing served changes: `base450m_cont` stays the served base, and every seat stays on
  it, until this order passes and the seats are retrained in orders of their own.
- **One change.** Nothing else moves between the two bases; a value that cannot be matched is said in the report.
- Colab: Cowork runs both sessions in Nick's browser and says in the inbox the speed of the first hour before going on.

## Out of scope
- The seats on the new base (talk, programs, the read): their own orders, after this one.
- 0107's six small runs: held behind this order for Colab time (the block and its tests are shared).
- 0105's step 3 trainings: held until this order says which base the seats live on. 0105's step 2 measurement goes on.
- The 4-token conv, `highway=both`, upcycled experts (H-E25), grilly2's gate kernel.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
