# 0108 — A new base on a new MinGRU block (highway gates, a causal conv, a SiLU output gate), at the current base's tokens and recipe
status: in progress (Code B, 2026-12-05; run 1 failed; the three short arms ran 2026-12-08: arm 3 passes)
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

## Run 1 as it went (Cowork, 2026-12-08, from `runs/base_hw/train.log` and its metrics on Drive)
- **As ordered** (2026-12-05 19:41: d 1,024, 131,072 tokens a step, lr 6e-4): the loss went to NaN at step 50. The
  gradient norm was 65.18 at step 30.
- **lr 6e-5, still d 1,024** (19:44): it ran to step 310 with the gradient norm about 2, then was restarted by hand at
  another width.
- **d 1,280 from 19:57** (Nick: "I made it a bit larger with 1280 instead of 1024"): out of memory at a sequence of
  1,596, other batch shapes, seven starts lost to uncorrectable ECC errors on the card (20:11 to 20:19), then micro 32
  x accum 3 = 98,304 tokens a step. The stop rule was moved to step 18,000 (+0.15, later +0.05).
- **lr 8e-5:** NaN at step 320. **lr 1e-5** (21:02): NaN at step 11,670. **Resumed from step 10,413 at 8e-6**
  (2026-12-07 11:46): NaN at step 11,000.
- **Gradient norm at lr 1e-5:** a median of 4.73 to 5.62 in every 1,000-step window from step 1,000 to 11,660, above
  the clip (1.0) at every logged step. Today's base: medians 0.456 (steps 300 to 1,000) and 0.386 (1,000 to 2,000),
  never above 1.05 after step 300 (logged every 10 steps).
- **Held-out at the same step, not the same tokens** (98,304 against 131,072 a step): at step 2,000, mix 5.2871
  against today's 3.1196 (+2.1676), `copy` 12.552 against 4.676; at step 11,000, mix 4.0069 against 2.6314 (+1.3754),
  `copy` 12.026 against 1.561.
- **Read:** the block as ordered does not train at today's recipe, and the order allowed no tuning. The later runs
  changed the width, the batch, the learning rate and the stop rule, so they do not answer the order either. The likely
  cause: no norm is left in a MinGRU layer, so nothing bounds the activations across 21 of them. The design Nick shared
  on 2026-12-05 kept an RMSNorm before every mixer and a norm before the SiLU gate. Run 1 is not resumed; its slots
  stay on Drive.

## Three short arms at the base's shape (Nick, 2026-12-08: "yes")
Nick's point: 0107's small model (8 layers, about 6 of them MinGRU) can pass where a failure that grows layer by layer
shows only across 21 MinGRU layers. So the parts are tested at the base's own shape, short.
- **Shape and recipe:** run 1's as ordered: d 1,024, L 32, 131,072 tokens a step, lr 6e-4, warmup 300, seed 0, the same
  cache and draw. `CB_STEPS=21103`, so the schedule is today's, with a halt at step 2,000 (262,144,000 tokens), where
  today's base was still at its full rate. `[ref]` reads today's base at every evaluation, as now.
- **Not rerun:** today's block (its curve is `base450m_metrics.jsonl`), and `both` with the conv and the SiLU gate (run
  1's first start, NaN at step 50).
- **Arm 1:** `CB_HIGHWAY=mixer`; SwiGLU keeps its norm and residual.
- **Arm 2:** `CB_HIGHWAY=mixer CB_CONV=4 CB_OUT_GATE=silu`.
- **Arm 3:** `CB_HIGHWAY=off CB_CONV=4 CB_OUT_GATE=silu`: today's layer with both norms and residuals, the conv on the
  mixer's value path and the SiLU output gate inside the mixer. No norm before the gate (the pasted design's inner
  norm stays out of scope).
- **Lines, fixed here:**
  - **Stable:** no NaN to step 2,000, and the median logged gradient norm from step 300 to 2,000 at most 1.0 (the clip;
    today's 0.456 and 0.386).
  - **Learning:** the held-out mix at step 2,000 at most 3.1696 (today's 3.1196 + 0.05, the stop rule's margin).
    `copy` is reported (today's 4.676).
  - **Then:** the full base takes the arm with the lowest mix at step 2,000 among those that pass both lines; within
    0.02 of each other, Nick chooses. If none passes, no new base is trained on these parts and the order reports. The
    full run's width (1,024 as today, or 1,280) is Nick's call; at 1,280 today's base is no longer an exact reference,
    and the report says so.
- **Cost:** about 1.1 h of training an arm at run 1's first speed (65.5k tokens a second on that card), plus staging
  and evaluations.
- **Build (Code B, agent-b):**
  1. `highway.check` accepts `off` with the conv and the SiLU gate (arm 3), with the SwiGLU trim for the gate as now.
     Tests: with the conv at its initial weights and the gate off, today's layer exactly; `step()` token by token
     reproduces `forward()`; the parameters within 1% of 576M; the flags in the meta export and reload.
  2. `train_base.py`: `CB_HALT_AT=N` saves a slot at step N after its evaluation, writes `<name>_halted.json` (the
     step's held-out mix and sources, `copy`, the `[ref]` values and the median gradient norm from step 300) and exits.
     A rerun that finds that file does nothing. The schedule still comes from `CB_STEPS`.
  3. A notebook from the same builder (`base_hw_arms.ipynb`): an arm picker (`ARM = 1, 2 or 3`) that sets the flags,
     `CB_NAME=hw_arm<k>` and its own Drive folder (`runs/hw_arm<k>`), so nothing resumes from `base_hw`'s slots; a
     last cell that reads the halted files against the lines. `base_hw_pretrain` stays for the full run.
- 0107's six small runs stay held: they can still split the parts cheaply, but they cannot answer the depth question.

## The three arms (Cowork, 2026-12-08: Colab, A100, one session; Nick stopped arms 1 and 2 by hand)
- **Arm 1** (`CB_HIGHWAY=mixer`), 47.1k tokens a second: gradient norm 45.10 at step 120, 532.66 at 200, 2,409.03 at
  230 and 1,119.91 at 240, with the loss up to 8.216 at step 230 (today's base: 5.789, gradient norm 1.13). Stopped by
  hand after step 250, before the learning rate's peak; no halted record, so it fails the stable line.
- **Arm 2** (`CB_HIGHWAY=mixer CB_CONV=4 CB_OUT_GATE=silu`), 39.3k tokens a second: at step 120 the loss was
  39,868,870,656 and the gradient norm 1.0e16 (finite, so the run did not stop itself). Stopped by hand; fails the
  stable line.
- **Arm 3** (`CB_HIGHWAY=off CB_CONV=4 CB_OUT_GATE=silu`), 39.7k tokens a second, halted at step 2,000 after 1.91 h:
  - **Stable: PASS.** The median logged gradient norm from step 300 to 2,000 is 0.3887 (line 1.0), with no spike.
  - **Learning: PASS.** The held-out mix is 3.1247 against today's 3.1196 (+0.0052; line 3.1696). `copy` is 3.937
    against today's 4.676 (-0.738). On the way: -0.1272 at step 250, +0.0447 at step 500.
  - **Cost:** 15.6% fewer tokens a second than arm 1's block on the same card (39.7k against 47.1k). The CPU decode of
    this block is not measured yet.
- **Verdict, by the order's lines:** arm 3 is the only arm that passes both, so it goes on to the full base.
- **Read:** the two arms that take the norm away from the MinGRU mixer blew up in warmup; the conv and the SiLU gate
  inside today's norms and residuals train as well as today's block to step 2,000, with a lower `copy`.
- **Proposed (Cowork, Nick's call):** the full run 1 continues arm 3 from its step-2,000 slot at d 1,024. Arm 3 ran
  with run 1's recipe and schedule (`CB_STEPS=21103`, the same seed and draw), so going on from step 2,000 is the run
  the order asks for, with today's base as an exact reference, and saves 1.9 h. It adds 0108's stop rule (step 8,000,
  +0.05) and drops the halt. At 1,280 the run starts over and today's base stops being an exact reference.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
