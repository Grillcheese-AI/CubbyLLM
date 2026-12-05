# 0107 — Highway gates in place of the norms: a matched A/B on Colab at H-D4's shape
status: in progress (Code B, 2026-12-05; the notebook is ready for Cowork's run on token_cache_base)
written: 2026-12-05 by Cowork (Nick shared the claim with "maybe to test", then "yes for colab") · approved: 2026-12-05 by Nick ("yes for colab") · taker: Code B (Cowork's proposal: the code, the tests and the notebook are CPU work; Cowork runs the notebook in Nick's browser) · hypothesis: H-D6 (new)

## Why
**The claim** (the text Nick shared, 2026-12-05; its source is not checked here): a highway connection is a residual
with one more linear layer on the input. For MinGRU it widens the input projection by one hidden-width block. The gate
is on the output only, not on the state, so it does not break the prefix scan. For small nets the wider matmul is
about free and saves a norm; for larger nets it adds capacity. In its authors' experiments it did as well as RMSNorm
or better.

**Today's trunk** (`mingru.py`, `hybrid.py`): each layer is RMSNorm → mixer → +x, then RMSNorm → SwiGLU → +x, with
windowed attention as the mixer on every third layer. Our MinGRU mixer already has three d×d projections (the gate,
the value and the retention), not the textbook two. A highway gate is a fourth:
o = σ(W_o·x + b_o), y = o ⊙ mixer(x) + (1 − o) ⊙ x, with no norm in front. The gate reads only the current input, so
the recurrence, the parallel scan and the fixed-size decode state do not change.

**Why for Cubby:** 0099 found that much of a token's 31 ms on grilly2 is not arithmetic. A norm is a reduction of its
own in every layer, while the gate can ride in the same wide projection as the other three. If the loss holds, the
next base decodes with less work a layer. Not for `base450m_cont`: it was trained with the norms, so dropping them
means a new base (0100 asks how much text that base needs).

- **What it brings:** a trunk block with one wide projection where today there is a norm and a residual, measured
  at the scale H-D4 and H-D5 were.
- **Over a conventional model:** a transformer's norms sit on its attention path; Cubby's recurrent layers can trade
  theirs for a gate without touching the scan that makes its decode state fixed.
- **In plain words:** a cheaper way to keep each layer stable, tested on rented GPUs before the next base is built.

## Build
1. **The block** (`cubbyllm/model/backbone/mingru.py` and `hybrid.py`): an argument `highway` on both backbones:
   - `"off"`, the default: today's block, unchanged;
   - `"mixer"`: on the MinGRU layers, the mixer's norm and residual are replaced by the gate; SwiGLU keeps its own;
   - `"both"`: SwiGLU's too, with a gate of its own.
   Attention layers are unchanged in every arm, and so is the trunk's final norm if it has one. The gate is the
   classic highway (the convex mix above), its bias initialised to −1 so that a new layer passes mostly its input,
   as highway networks start; the code says so. On CUDA the gate joins the mixer's three projections in one (d, 4d)
   linear; the fused Triton scan takes the first three as today. `step()` does the same per token.
2. **Matched size:** in the highway arms, SwiGLU's hidden width in the MinGRU layers is trimmed so the backbone's
   parameters match today's within 1%; the trim is reported.
3. **`validation/train_colab.py`:** `CB_HIGHWAY=off|mixer|both`, passed to the backbone and written into the
   checkpoint's meta beside `CB_BACKBONE`, so the needle probe rebuilds the right block.
4. **The notebook** (`notebooks/_build_highway_0107.py` writes `highway_0107.ipynb`): six runs at H-D4's shape
   exactly: d=512, L=8, the hybrid with attention every third layer and a 512-token window, the 128k byte-level BPE
   token cache on Drive, about 0.98B tokens a run, and H-D4's batch, sequence length, learning rate, warmup and
   schedule (Code B reads them from H-D4's logs and writes them into the notebook). Arms `off`, `mixer` and `both`,
   seeds 0 and 1. Resumable by run; each run's checkpoint and log on Drive. Then the needle probe
   (`exp_needle_recall` or `exp_needle_forward`, as H-D5's scale read ran) on each checkpoint at 256, 512 and 1,024
   tokens, with its shuffled and untrained controls. If H-D4's token cache is no longer on Drive, the order stops and
   says so: no other corpus without Cowork.
5. **Decode time, at home:** each arm's `step()` per token on the CPU at batch 1 (the median of 1,000 tokens after a
   warm-up), and the number of kernels a layer launches. The time on grilly2 is a later order, only if the gate passes.

## Acceptance (pre-registered)
- **The seed gap:** |held bpc of `off` seed 0 − held bpc of `off` seed 1| at the end of training.
- **Gate (H-D6 holds: "as well or better"):** an arm whose held bpc is no worse than today's by more than the seed gap
  on both seeds, whose needle recall at 256 and 512 tokens is within 5 points of today's, with no run diverging and no
  more loss spikes than today's runs. A run diverges when its loss is NaN, or above twice its running mean for more
  than 50 steps; a spike is a step whose loss is above 1.5 times its running mean.
- **Better:** held bpc below today's by more than the seed gap on both seeds.
- **Kill line:** held bpc worse than today's by more than the seed gap on both seeds, or any run of the arm diverges.
- **Reported, not gated:** the loss curves, training tokens a second, the largest gradient norms, the CPU decode
  times and kernel counts, the needle at 1,024 by depth.
- **Tests:** `highway="off"` gives today's output exactly (same weights, same input); for `mixer` and `both`, `step()`
  token by token reproduces `forward()` (the hybrid's decode-equivalence test), the decode state does not grow with
  the context, and the scan receives the same tensors as with the gate off at equal weights (the gate never enters
  the recurrence).

## Constraints
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim). The default is `off`: nothing
  served changes, and `base450m_cont` and grilly2 are not touched.
- **Colab time:** six runs of about 0.98B tokens. The notebook prints each run's time, and Cowork says in the inbox
  how long the first took before the other five start.
- The corpus cache as H-D4 read it: its manifest hash printed by every run and the same in all six.

## Out of scope
- grilly2's kernel for the gate and the decode time on the card: a follow-up, only if the gate passes.
- A new base: with 0100's result and this one.
- Norm-free attention layers, other gate forms (a gate added on top of the residual, a gate per head): only if this
  one passes and a reason is written.

## The corpus, named before any run (Cowork, 2026-12-05, after Code B found H-D4's cache gone)
- **What is on Drive:** H-D4's `token_cache` folder (2026-07-30, at the top of My Drive, beside `cubbyllm/`) still
  exists, but it holds only the sources' `.sig` files, a `parts/` folder with nothing found in it, and one small shard (`pretrain_ext.u32`,
  3.6 MB); the large shards and `ab_mingru.pt` / `ab_hybrid.pt` are gone (Cowork's search of Drive, trashed included).
- **The six runs read `cubbyllm/token_cache_base`** (2026-09-23, the base's own cache, the same 128k byte-level BPE).
  The arms are matched against each other, so the A/B holds on it; H-D4's own numbers stop being a reference, and the
  `off` arm is the reference instead. Its manifest hash is printed by every run and is the same in all six.
- **H-D4's settings, as Code B read them from `notebooks/_build.py` at `b0c30e2a`:** d 512, L 8, 8 heads, attention
  every third layer, window 512, batch 32, sequence 1,024, 30,000 steps (0.98B tokens), lr 3e-4, warmup 2,000,
  gradient checkpointing on.

## Two additions before any run (Nick, 2026-12-05: "yes")
From a design Nick shared the same day (a two-level chunked log-space scan for MinGRU). The fused kernel
(`mingru_triton.py`) already scans in chunks carried across chunk edges, in float32 and not in log space, so what is
left is the torch fallback and the runs' setting.
- **The kernel in every run:** all six runs set `CB_MINGRU_TRITON=1`, the same in every arm; the highway gate stays
  outside the kernel, which takes the mixer's three projections as today. If the kernel does not build on the
  session's GPU, all six run on the torch path and the report says so.
- **The fallback's precision at length** (`tests/model/backbone/`, CPU): `_log_domain_scan` against the exact
  recurrence in float64 at 1,024, 2,048, 4,096 and 16,384 tokens, with random gates over the mixer's range and with
  the gates `base450m_cont`'s own layers give on a passage of English text. Reported: the largest absolute and relative
  error of h by length. **Line, fixed here:** if the relative error at 4,096 tokens is above 1e-3, the fallback scans
  in chunks of 64 carried across chunk edges (the same recurrence, the trained weights unchanged), with a test that pins
  it to the exact recurrence; below the line, nothing changes and the numbers are kept.

## Held behind 0108 (Cowork, 2026-12-05)
Nick chose to test a new block on a full base first (0108: today's base's shape, tokens and recipe; on the MinGRU
layers the highway gates on both sub-blocks, a width-4 causal conv and a SiLU output gate). The six runs here wait for Colab time behind it; the block, its tests, the precision check and the
notebook are done and shared with 0108. What 0107 would still add: `both`, and the gap between two seeds.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
