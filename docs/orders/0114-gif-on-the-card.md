# 0114 — 0053's GIF neuron on the card (grilly2): one kernel a timeline
status: done (Cowork's review, 2026-12-10: every line met, the numbers match the logs; merging grilly2's `gif` and turning `CB_GIF_CARD` on where Cubby is served are Nick's calls)
written: 2026-12-09 by Cowork · approved: 2026-12-09 by Nick ("grilly2 now", after Code B's finding in 0110) · hypothesis: none (an engineering order)

## Why
Nick's rule is that SNN work runs on grilly2. Three parts of Cubby run 0053's GIF neuron (`cubbyllm/selfimprove/gif.py`)
in numpy on the CPU: 0053's learner (`selfimprove/fastlearn.py`), 0097's text input (`snn/afferent.py`, 8,192
neurons) and 0110's timeline of frames and words (`snn/timeline.py`). Code B found that grilly2's LIF step cannot
stand in (0110, item 6): it fires one binary spike a step against a fixed threshold, where the GIF fires up to L = 16 a
step and its threshold adapts.

grilly v1 had this neuron. `shaders/gif-prosody.glsl` in the v1 checkout is the same GIF (multi-bit spikes 0..L, soft
reset, adaptive threshold) with prosody gains on top; grilly2's audit of v1 dropped it because nothing used it
(`docs/v1-shader-audit.md`). v1's `gif-neuron.glsl` is another neuron (a gated LIF with an adaptation current, dropped
as unvalidated, with two bugs on record) and is not this one.

v1 dispatched once a step. GIF neurons do not talk to each other, so one thread can run its neuron through every step
of a timeline in one dispatch. 0097 and 0110 also hold each piece's current for T = 8 steps and keep its spike count;
in the kernel, the (pieces x T, neurons) array numpy builds for that (an hour of frames is about 7,200 x 8 x 8,192
floats) never exists.

- **What it brings:** Cubby's neurons run on the card in one pass a timeline, so watching an hour of video, reading a
  turn, or a learning day's states costs the card a moment instead of the CPU's loop.
- **Over a conventional model:** a spiking input stage usually needs its own framework or a CPU simulator; here it is
  one kernel in the same torch-style library that runs the trunk, with the same numbers as the reference neuron.
- **In plain words:** the part of Cubby that turns what it sees and hears into spikes runs on the graphics card, much
  faster, and gives exactly the same spikes.

## Build
**grilly2** (a branch `gif` from `public-cleanup`; merging it is Nick's call):
1. `crates/grilly-core/shaders/g2-snn-gif.glsl` and `crates/grilly-snn/src/gif.rs`, forward only, ported from v1's
   `gif-prosody.glsl` without the prosody gains. In: currents (B, P, N), state v and theta (B, N). Push: P, N, `hold`
   (each piece held this many steps, at least 1), L, `decay` (computed on the host and rounded to float32, as numpy
   rounds it), threshold, alpha. Out: spikes (B, P, N), each piece's spikes summed over its hold steps, and v', theta'.
   One thread per (batch, neuron), looping over the pieces and their steps. Each step is `gif.py`'s arithmetic in its
   order: `v = v * decay + i`; `lim = L * theta * 2`; `v = clamp(v, -lim, lim)`;
   `s = clamp(floor(v / (theta + 1e-6)), 0, L)`; `v = v - s * theta`; then, when alpha > 0,
   `theta = theta + alpha * s - alpha * (theta - threshold)`. No contraction (`precise`), and the division correctly
   rounded (as `g2-quantize-q8` does it), so the card can match numpy bit for bit.
2. `python/grilly/snn/neuron.py`: `GIFNode(L=16, tau=10.0, dt=1.0, v_threshold=1.0, alpha=0.01, hold=1,
   step_mode="m")` in the file's own style: v and theta are state (`reset_net` clears them), the input is time-first;
   `"m"` is one dispatch for the whole input, `"s"` one step. The composed path is written in grilly's torch API only,
   so the same code runs on torch (the 1:1 rule); the kernel and the composed path are bit-exact (grilly2's rule).
   No backward in this order: an input that needs a gradient is refused with a clear error.
3. Tests in grilly2's style (`crates/grilly-snn/tests/`, `docs/testing.md`): the kernel against the recurrence above
   in float32, spikes `==`, v and theta to 1e-6 relative; kernel against composed, bit-exact; `docs/kernels.md` gets
   its row.

**CubbyLLM** (master):
4. `cubbyllm/ops/grilly_gif.py` (only `ops/` imports grilly): `CardGIF` with `gif.GIF.run`'s contract
   ((batch, T, n) currents -> spikes, (v, theta)), plus `run_held(currents (pieces, n), T) -> counts (pieces, n)`,
   the shape `afferent.Neurons.run` returns.
5. `CB_GIF_CARD=1`, off by default: `afferent.Neurons.run` (0097 and 0110's timeline) and `fastlearn`'s encoder
   (0053) take the card's GIF. Off, numpy, bit for bit as today (a test pins it). A grilly2 without `GIFNode` says so
   once and numpy runs.

## Acceptance (pre-registered)
- **Equality:**
  - 0053's fixture (`tests/fixtures/gif_cubemind_spikes.json`, cubemind's recorded spikes) on the card: spike for spike.
  - Seeded currents at 0110's size (4,096 pieces held 8 steps, 8,192 neurons, a range that reaches L): spike counts
    equal on at least 99.99% of (piece, neuron) pairs, none off by more than 1, v and theta to 1e-5 relative. Equal
    everywhere is what the build aims for; the margin is for a floor on a rounding boundary, and every difference is
    reported.
  - The kernel and the composed path bit-exact; the composed path on torch equal to it on grilly2.
- **Speed (the gate):** an hour of 0110's timeline (`bear2`'s frames and words, its offset calibration of 24 runs
  included) at least 5 times faster on the card than numpy on the CPU (6 threads), on this machine.
- **Kill:** not faster than the CPU. Then the flag stays off and the Report says where the time goes.
- **Reported, not gated:** 0097's text turns and a 0053 day, CPU against card; the first call's cost (the pipeline
  build); with the flag on, 0110's held read numbers against Code B's CPU read (the same within the equality rule).

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claims), and grilly2's (its
  torch-style API, no import of v1, its test tolerances).
- **This machine's `python3` imports grilly2 from its checkout** (a `.pth` to `python/`), so rebuilding grilly2's
  extension changes what every session here imports. Build while the card is free, say so in the inbox before and
  after, and keep grilly2's own tests passing (the LIF kernel unchanged).
- No download. Code B's 0110 held read runs on the CPU meanwhile; its CPU numbers are this order's baseline.

## Out of scope
- A backward pass (surrogate gradients through multi-bit spikes), a learnable tau, v1's prosody gains and its gated
  `gif-neuron`; merging the grilly2 branch (Nick's call); 0110's step 2.

## Report
- **Commits:** grilly2 `d777593` on branch `gif` (from `public-cleanup`; local, in the worktree `grilly2-gif`, so the
  checkout `python3` imports is unchanged; not pushed, not merged: Nick's call). CubbyLLM `3c8e09b` and this one.
- **Files:** grilly2: `crates/grilly-core/shaders/g2-snn-gif.glsl`, `crates/grilly-snn/src/gif.rs` (+ `lib.rs`),
  `crates/grilly-py/src/snn.rs` (`snn_gif_run`), `python/grilly/snn/gif.py` (`GIFNode`; exported, `reset_net` clears
  it), `crates/grilly-core/shaders/g2-common.glsl` (`div_ieee`), `docs/kernels.md`, tests below. CubbyLLM:
  `cubbyllm/ops/grilly_gif.py` (`CardGIF`, `card()`), `snn/afferent.py` and `selfimprove/fastlearn.py` behind
  `CB_GIF_CARD=1`, `validation/bench_gif_card_0114.py`, `validation/bench_gif_small_0114.py`.
- **Tests:** grilly2 `crates/grilly-snn/tests/gif.rs` (3: every step and held pieces against a float32 recurrence,
  `==` on counts, v and theta, across launches; refusals), `tests/python/test_snn_gif.py` (7: kernel = composed =
  numpy; composed on grilly = on torch; `/` against torch; step modes, reset; a gradient refused),
  `test_float_precision.py` (div and reciprocal now asserted bit-exact). Full suites on `gif`: cargo 41 binaries,
  0 failed; pytest 1,203 passed, 13 skipped; fmt, clippy `-D warnings` clean. CubbyLLM `tests/ops/test_grilly_gif_0114.py`
  (4: off = numpy; a grilly without GIFNode says so once; cubemind's fixture on the card; the held timeline and the
  encoder bit-exact), the snn/fastlearn tests unchanged (55 passed).
- **Measured** (RX 6750 XT; CPU arm 6 threads, the other sessions idle; `validation/logs/bench_gif_card_0114_*`):
  - **Equality:** cubemind's fixture spike for spike. 0110's size (4,096 pieces x 8 steps x 8,192 neurons, 59% of
    counts at L or more): **100% of counts equal**, v and theta identical (line: 99.99%, none off by more than 1).
    Kernel = composed path bit-exact; composed on torch = on grilly2.
  - **Speed (the gate, 5x): met.** `bear2` with its 7,981 words (44,345 rows), offset calibrated (24 runs) then run:
    CPU 497.0 s, card 53.8 s, **9.2x**; the same offset and activity. (A synthetic hour of 36,364 rows: 8.6x.)
  - **Where the card's time goes:** the kernel is 0.05-0.12 s for the hour; each run copies its 1.2-1.45 GB of
    currents up and the counts back (about 1 s each way). Calibration re-copies the same rows 24 times; keeping them
    on the card (the offset added there) would take most of what is left. Not done here.
  - **Reported:** 0110's held read with the flag on (`snn_timeline_0110_card_0114_2026-12-10.json`) is identical to
    Code B's CPU read (pooled, event, calibration, every file), at about 28 ms a minute of video against 330. A 0053
    day: calibration over 500 states 25.5 s -> 2.7 s, a request 1.5 -> 1.35 ms; a 0097 turn of 20 words 8.1 ->
    1.25 ms; outputs equal. The first call (pipeline build, device open): 0.11-0.16 s.
- **Not verified here:** CI's lavapipe runner (its skips by name may need the new tests); grilly2 on NVIDIA/Colab.
- **Found on the way:**
  - **grilly2's elementwise `/` was not torch's**, and the order's "composed on torch = on grilly2" needs it: native
    division is a reciprocal times the numerator, 2 ulp off, and wrong at the ends (3e38/3e38 gave 0, inf/3e38 NaN,
    0/1e-40 NaN). `div_ieee` (operands scaled to [1, 2), `div_rn`, rescaled; IEEE's zeros, infinities and NaNs;
    subnormals flushed as the card flushes them) replaces it in `BIN_DIV` and `UN_RDIV_S`: 0 of 56,730 normal
    quotients now differ from torch. This changes every `/` in grilly2 (the full suite passes); `div_rn` alone left
    38 one ulp off (its residual subnormal on tiny numerators). Divides inside other kernels are unchanged.
  - The worktree build needs `VMA_INCLUDE_DIR` pointed at the main checkout's submodule (the worktree has none).
- **Questions:** merging `gif` into grilly2 (the divide change is in it too, and could go alone first).
