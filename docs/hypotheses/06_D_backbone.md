<!-- sharded: part of the hypothesis document; the rules (section 0) and the map are in CUBBYLLM_HYPOTHESES.md -->

## 6. Group D — Backbone architecture hypotheses

This group comes from a single "trillion-parameter architecture blueprint" document the user supplied "to validate and
see how it fits." It bundles dynamic tokenization (already covered in Group C), a BDH+TTT backbone, a GCE controller
(already the central bet, H0), and AIMC hardware (Group E) into one end-to-end pitch, plus a multiplicative
energy-savings calculation. It should not be adopted as a package — each piece is at a different maturity level, and the
blueprint itself is a synthesis document, not an implementation.

**H-D1 — BDH's Q=K constrained attention-free recurrence is a candidate backbone for CubbyLLM, one option among others
including cubby-lm's MinGRU approach.** Status: PLAUSIBLE — BDH and its `bdh-cl` continual-learning extension are real
published architecture work, but the efficiency numbers attached to them (35x faster training, 10x lower inference) come
from CIFAR-10/Sudoku-scale experiments, not LLM-scale text modeling. Since CubbyLLM's backbone is being chosen fresh
rather than inherited, this is a genuine head-to-head decision, not a replace-in-place question. **Validate** at small
scale on a real token-modeling task before assuming these numbers transfer — image/puzzle-benchmark speedups are not
evidence about a multi-billion-parameter text model.

**Validation result (2026-07-23 campaign): VIABILITY checked, real decision still deferred.** Matched-size char-LM
bake-off (`validation/exp_d1_backbone.py`, d=128/L=4/2500 steps, real valid.txt, cubby-lm's ACTUAL MinGRULayer
imported): an attention-free Q=K recurrence learns text competitively (1.584 bpc, far ahead of small softmax attention's
2.470) at lower per-step latency — but **MinGRU is the best learner here** (1.454 bpc, +0.13 over the Q=K mixer).

**RESOLVED (2026-07-23): the in-architecture bake-off picked MinGRU.** `validation/exp_d1b_backbone_bakeoff.py` plugged
four candidates into the *real* assembled `CubbyModel` (frozen router → hybrid embedding → backbone → hardened memory →
learnable head) on the real subword-TinyStories setup, matched budget, every non-backbone component built from the same
per-component seed so the backbone was the only variable. Held-out perplexity / bpc: **gru 34.0 / 1.300, mingru 34.8 /
1.308, bdh(Q=K) 49.1 / 1.435, attn 48.0 / 1.427.** Two clean clusters: gated recurrence (GRU, MinGRU) beats the
attention-free Q=K recurrence and softmax attention by ~10% bpc at this scale. GRU vs MinGRU is within single-run noise,
but MinGRU matches GRU's quality at **25% fewer backbone params**, with the log-domain parallel scan (throughput at
scale, where GRU's kernel is sequential) and continuity with cubby-lm. **User decision: MinGRU is the package default
backbone** (`cubbyllm/model/backbone/mingru.py`, `MinGRUBackbone` — a RMSNorm + MinGRU-recurrence + SwiGLU trunk; the
interface-only `base.py` keeps alternates pluggable). The 35×/10× BDH efficiency claims remain untested (need scale + a
faithful BDH impl); at this scale BDH-Q=K is a viable-but-not-winning contender.

**H-D4 — the H-D1 bake-off chose the backbone on bpc, which is blind to content-based retrieval; a windowed-attention
hybrid beats pure MinGRU on long-context recall, at bounded state.** Status: **scale-VERIFIED (2026-08-04) —
decisively.** *(Renumbered from a duplicate H-D3; the energy-claim H-D3 below predates this entry.)* The H-D1 bake-off
scored on held-out **bpc** — a next-token-prediction metric. Attention's mechanistic edge is *content-based lookup*
("where did this token appear before, and what followed it"), the induction-head circuit, which barely shows up in
average perplexity and is exactly what a long-document/needle capability needs. So H-D1 resolved the backbone on the one
axis that cannot see the thing at issue. The dense-induction probe (`validation/exp_d3_induction.py`, canonical
repeated-sequence task, per-position loss on the second half, d=128/L=6, multi-seed) measures it directly. Result,
sweeping distance across the window (`window=96`): at **T=64 (within window)** pure MinGRU **0%**, full-attention hybrid
**100%**, windowed hybrid **100%** — bounded state; at **T=256 (beyond window)** MinGRU **0%**, windowed hybrid **0%**
(collapses to MinGRU, as it must — a 96-token window cannot reach 256 back), full-attention hybrid still **100%**
(unbounded). So the windowed arm buys distance-robust recall out to ~window (×depth for stacked layers) at *fixed,
context-independent* state, and no further; full attention solves at any distance but only by paying a KV cache that
grows with context. The mechanism is controlled, not inferred (verified: within-window 100% by step 100; beyond-window
`W=16,T=32` stuck at chance). This is cubby-lm's own production shape (attention every 3rd layer, 8 of 22,
`trunk_torch/blocks.py`), which CubbyLLM had dropped without a decision. **Why windowed, not full:** full attention
keeps a KV cache that grows with context, breaking the O(1)-decode guarantee
(`tests/model/test_mingru_decode.py::test_state_size_is_independent_of_context_length`) that the inference-cost thesis
rests on; a sliding window keeps per-attention-layer state at O(window) = constant. **Built:**
`cubbyllm/model/backbone/hybrid.py::HybridBackbone` (MinGRU + windowed attention every Nth, **RoPE** on the attention so
it is position-aware — the package has no other positional signal and MinGRU-implicit position would leave layer-0
attention blind; RoPE also extrapolates train-S to the 4096 needle length; bounded-KV `step()` that reproduces
`forward()` even across window slides), `__wiring__ = STANDALONE` (pluggable alternate, **not** the default), drops into
`CubbyModel` with no assembly change; `tests/model/backbone/test_hybrid.py` (8) pins decode-equivalence, bounded state,
window reach + the ~depth×window compounding of stacked windows, and RoPE position-awareness. Wired through
`train_colab.py` (`CB_BACKBONE=hybrid`, meta-recorded) and `exp_needle_recall`/`exp_decode_throughput` (reconstruct
backbone from meta) so the A/B is a single flag. **Kill criterion / open:** (1) toy-scale only — re-run at the 413M
shape on real **needle recall across lengths**, pure-MinGRU vs windowed-hybrid, before making the hybrid the default;
(2) the honest limit for the 1M-context pitch — *no* bounded-state model does arbitrary-distance recall; windowed
attention extends distance-robust recall to ~depth×window tokens at fixed state, and beyond that recall falls back to
what the recurrent state retains. `validation/exp_d3_induction.py`, `validation/logs/exp_d3_*`.

**Scale result (2026-08-04): DECISIVE — kill-criterion (1) retired.** Two matched runs, identical except `CB_BACKBONE` —
pure MinGRU vs windowed-hybrid (MinGRU + windowed attention every 3rd of 8 layers, `window=512`, RoPE), d=512 / L=8 /
~0.98B tokens each — scored on `exp_needle_recall` (PMI, shuffled + untrained controls, argmax-spread check) across
lengths **256 / 512 / 1024 / 4096**. Floor: MinGRU's shuffled control ~15%, untrained ~33% (a PMI base-rate residual),
chance 12.5%. **Pure MinGRU (trained): ~28–32% at every length** — barely above its own shuffled floor, flat, weak.
**Windowed hybrid (trained): ~98% at 256, ~100% at 512** (every depth except the window-edge depth 0.0 = 41.7%), and at
**1024 the depth pattern IS the window, drawn to a single step:** `16.7 / 16.7 / 8.3 / 91.7 / 100` — chance while the
needle sits beyond the 512 window (depths 0.0–0.5), near-perfect once it is inside it (depths 0.75–1.0), the transition
landing exactly at the window boundary. Recall is a pure function of one variable — **needle-to-query distance vs
window**: inside → ~100%, outside → chance. That fingerprint rules out memorisation or artifact; it is the
sliding-window mechanism itself, at scale. So a windowed-attention hybrid gives near-perfect long-context recall within
its window at bounded, context-independent state, and pure recurrence does not (**98% vs 32%** at 256). The honest bound
is in the same data: beyond the window the hybrid falls to the floor like MinGRU — windowed attention buys perfect
recall to ~window (×depth for stacked layers), no further; recall *past* the window is the memory layer's job (rung
0.0.5, still unbuilt). **Decision: the backbone is the hybrid** — H-D1's "RESOLVED: MinGRU" is superseded; it was
resolved on the one metric (bpc) that cannot see retrieval. `validation/logs/needle_mingru.log`,
`validation/logs/needle_hybrid.log`.

**H-D5 — a trained per-token episodic memory (differentiable top-K read over the
beyond-window causal past, HDC as the O(1) index) extends recall past the window
that H-D4 bounded.** Status: **scale-VERIFIED (2026-08-05) — decisively.** Built:
`cubbyllm/model/recall/{read,store}.py`, interleaved into `HybridBackbone`
(`mem_every`). Success metric = the beyond-window depths of `exp_needle_recall`
(currently chance) rising off the floor. **Kill criterion:** the `exp_d5` toy gate
must show memory-on beating memory-off on needle-beyond-window recall before the
real-trunk run; if not, the design is wrong. Design:
`docs/superpowers/specs/2026-08-04-episodic-memory-design.md`. The store's
Hamming index is a **256-bit SimHash** (`sign(k · R)`, `R` a fixed random
projection), not single-bit `sign(k)` — Task 4 measured single-bit binarization
recovering only ~34% of the cosine top-K under small perturbation (too few bits),
and the 256-bit SimHash restores ~70% overlap, the honest-negative-result-first
finding this repo values. **Toy-gate result (2026-08-05, `exp_d5_episodic.py`,
D=128/L=4, window=32, induction distance T=128 > window, 6000 steps, RTX PRO 6000):
memory-ON 100.0% vs memory-OFF 0.8%** second-half (beyond-window) recall — a
decisive PASS of the kill criterion. This is also the re-run that resolves the
prior caveat: the pre-cosine green (99.9%) is reconfirmed at 100% now that
`MemoryRead.forward`'s top-K selection is **cosine** (changed from dot-product in
Task 5 to match the decode-time `EpisodicStore.retrieve_cosine` / Hamming path).
`validation/logs/exp_d5_episodic.log`.

**Scale result (2026-08-05): VERIFIED — decisively.** The memory-enabled hybrid
(D512 / L8 / attn_every=3 / window=512 / **mem_every=2**, ~0.98B tokens, matched to
H-D4's shape) scored on `exp_needle_recall` (PMI; shuffled + untrained + argmax-spread
controls) across lengths 256 / 512 / 1024 / 4096. **The beyond-window depths that were
at chance for the mem-OFF hybrid lifted to 33–58%, while in-window stayed 100%:**

```
              d=0%   d=25%  d=50%  d=75%  d=100%      (mem-OFF hybrid, same depths)
   len 1024 | 58.3   58.3   41.7   100    100         16.7 / 16.7 / 8.3 / 91.7 / 100
   len 4096 | 41.7   33.3   41.7   58.3   100         at the floor, depths 0.0–0.75
```

Real recall, isolated by three independent controls: the **shuffled-needle** control
(same model, true signal scrambled out) sits at the **~0–8% floor** — *below* chance,
i.e. the trained model actively rejects the wrong continuation; the **untrained model**
is uniform **16.7%** (chance on this setup); **argmax-spread** is diverse (8 winners /
240, top 17%) — not a degenerate single-token collapse. So beyond-window recall is
**2–3.5× the untrained chance and 4–7× the shuffled floor**, holds even at **8× the
window** (4096), and rises with proximity to the query (a real distance gradient — an
artifact would not respect distance). **The episodic memory carries recall past the
window at real scale — chance → ~50% beyond-window — while attention keeps in-window
recall perfect. Rung 0.0.5 complete.** Honest bound: it is a *learned, lossy* top-K read
on an undertrained (~0.98B-token) model, so ~40–58% (not attention's in-window 100%) is
the expected shape and should sharpen with training; the claim was "materially off the
floor," and 4–7× the floor across every beyond-window depth is emphatically that.
`validation/logs/needle_mem2.log`. (Running it needed one probe fix: `exp_needle_recall`'s
`_clone_bb` had to learn the memory decode-state shape — `9e07375`.)

**H-D2 — In-place Test-Time Training eliminates the KV-cache but is a compute-for-memory trade, not a free win.** The
blueprint proposes repurposing FFN projection layers as dynamically-updated fast weights during inference, updated via
local next-token-prediction gradients, to handle long context (128k tokens) without KV-cache memory-bandwidth cost.
Status: SPECULATIVE as a net win — TTT's per-token update is itself a gradient step, so inference compute per token goes
up even as cache memory goes down. **Validate** by measuring wall-clock/FLOPs per generated token with TTT-in-the-loop
versus standard KV-cache attention at matched context length — the blueprint only argues the memory side, not the
compute side, of this trade.

**Validation result (2026-07-23 campaign): compute side now measured (d=512, CPU, rank-1/NLMS-style update — the cheap
TTT variant).** TTT per-token cost is constant 0.253ms; KV-attention grows 0.545→210.4ms from L=1k→131k; measured
crossover **L≈1,024 (≈d)** — so on this shape the compute side *also* favors TTT for essentially all long-context
regimes, rather than opposing the memory win (1.0MB vs 536.9MB state at 128k). Two honest limits: full-backprop TTT
variants cost more than the rank-1 form measured, and — stated plainly — nothing here tests whether local-gradient fast
weights actually *retain* 128k tokens of usable context. The quality half still needs a trained model.
`validation/exp_d2_ttt.py`.

**H-D3 — HIGH SCRUTINY: the blueprint's ~2,250x (reduced to "~1,900x" after a 15% overhead haircut) total
energy-reduction claim should not be treated as a real number.** It's constructed by multiplying four
independently-sourced factors: ~90x from eliminating weight-loading via analog in-memory compute, 2.5x from
zip2zip-style sequence compaction, 5x from spike-based activation sparsity, 2x from softmax/KV-cache bypass. Status:
SPECULATIVE, and specifically flagged here because multiplying independently-sourced efficiency claims from four
different papers/contexts is not evidence they compose in one real system — savings mechanisms frequently target
overlapping bottlenecks (if weight-loading is already ~90x cheaper via analog compute, the marginal value of also
cutting softmax cost is not obviously still a clean independent 2x on top), and none of these four numbers were measured
together in a single working pipeline anywhere in the source material. **Validate only by building an integrated
small-scale prototype and measuring the composed number directly.** Treat 1,900–2,250x as a theoretical ceiling under
best-case independence assumptions, never as a planning number.

**H-D6 — Added 2026-12-05. A highway gate on a MinGRU layer's output can take the place of its pre-norm and residual
at no loss, and it keeps the parallel scan and the fixed-size decode state.** Status: **FALSIFIED at the base's shape**
(0108 arm 1, 2026-12-08); OPEN at 0107's small shape. Source: a
claim Nick shared on 2026-12-05, not checked against its own source: a highway connection widens MinGRU's input
projection by one hidden-width block, its gate is on the output only so the prefix scan is untouched, and it "did as
well or better than RMSNorm". In this trunk the gate is a fourth d×d projection beside the mixer's three:
o = σ(W_o·x + b_o), y = o ⊙ mixer(x) + (1 − o) ⊙ x. **Why it matters here:** 0099 found much of a token's 31 ms on
grilly2 is not arithmetic, and a norm is a reduction of its own in every layer, while the gate rides in the wide
projection. **Test:** 0107, at H-D4's shape (d=512, L=8, attention every third layer, window 512, about 0.98B tokens
of the token cache), today's block against the gate on the mixer and on both sub-blocks, parameters matched, two seeds.
**Holds** if an arm's held bpc is within the seed gap of today's on both seeds, with the needle at 256 and 512 within
5 points and no divergence; **falsified** if it is worse by more than the seed gap on both seeds or a run diverges.
Not for `base450m_cont`, which was trained with the norms. **At full scale (2026-12-05, Nick):** order 0108 trains a base of today's
shape, tokens and recipe with a new MinGRU block (Nick, the same day: the gate on both sub-blocks, with H-D7's
conv and SiLU output gate); held-out mix against `base450m_cont`'s 2.3615 after
run 1 and 2.2265 after run 2, within 0.03 as good, 0.03 below as better, a stop rule at about 1B tokens. **Run 1 (2026-12-08):**
with H-D7's parts, `both` went to NaN at step 50 at today's recipe (see H-D7). The gate on the mixer alone, at the base's
shape, is 0108's short arm 1. **Arm 1 (2026-12-08):** at today's recipe and the base's shape, gradient norms of
532.66 to 2,409.03 between steps 200 and 240 in warmup, stopped by hand after step 250: **FALSIFIED at the base's
shape.** 0107's small runs, held, would only say whether it holds at 8 layers.

**H-D7 — Added 2026-12-05. A causal depthwise conv of width 4 on the MinGRU mixer's value path and a SiLU output gate
on its result, with H-D6's highway gates in place of the norms, make a block that trains a base at least as well as
today's at equal tokens, at a decode state still fixed in size.** Status: **FALSIFIED as stated** (2026-12-08, order
0108 run 1). Source: Nick,
2026-12-05 ("I want conv and the gate in"), from a scan design he shared the same day; the conv is what Mamba and
Griffin carry for sharp local patterns, the SiLU gate is the output gating of gated linear recurrences. The conv starts
as the identity, so a new layer starts as today's; it adds three past values a layer to the decode state. **Test:**
0108, a full base of today's shape, tokens and recipe with the block on its 21 MinGRU layers; the stop rule at about 1B
tokens and the bars against `base450m_cont` (2.3615 after run 1, 2.2265 after run 2, 0.03 either way). Three changes
at once: the result is the block's; 0107's small runs can split them afterwards.
**Result (2026-12-08):** at today's recipe (d 1,024, 131,072 tokens a step, lr 6e-4) the loss went to NaN at step 50,
and the order allowed no tuning. Off-spec runs at d 1,280 and 98,304 tokens a step went to NaN at step 320 (lr 8e-5)
and step 11,670 (lr 1e-5); at lr 1e-5 the gradient norm's median was 4.73 to 5.62 in every 1,000-step window, every
step clipped, and the held-out mix at step 11,000 was 1.3754 above today's base at the same step. The likely cause is
that no norm is left in a MinGRU layer. **Next:** 0108's three short arms at the base's shape (2,000 steps each): the
conv and the gate behind the mixer's highway gate with SwiGLU's norm kept (arm 2), and with today's norms kept and
no highway gate (arm 3).
**Arms (2026-12-08):** arm 2 blew up at step 120 (loss 39,868,870,656); arm 3, with today's norms kept, passed both lines
at step 2,000 (see H-D8).

**H-D8 — Added 2026-12-08. A causal depthwise conv of width 4 on the MinGRU mixer's value path and a SiLU output gate
on its result, inside today's pre-norms and residuals, train a base at least as well as today's block at equal tokens,
at a decode state still fixed in size.** Status: **OPEN** (order 0108, the full run). Source: H-D7's failure and 0108's
arm 3 (Nick, 2026-12-08). **So far:** at step 2,000 of run 1's recipe at the base's shape, the held-out mix is 3.1247
against today's 3.1196 (+0.0052), `copy` 3.937 against 4.676, the median gradient norm from step 300 0.3887, at 39.7k
tokens a second against 47.1k for the highway mixer on the same A100. **Test:** 0108's full runs with this block, on
the order's acceptance lines (2.3615 + 0.03 after run 1, 2.2265 within 0.03 after run 2, `copy` at most 1.255, the
stop rule at step 8,000). The CPU decode cost of the conv and the gate with the norms kept is measured there.

**H-D9 — Added 2026-12-10. Experts upcycled into the base's FFNs on the layers where the domains' Fisher
importance differs most (a shared core of each layer's 1,024 most important dimensions, four routed copies of the
other 1,024, a learned top-1 router started from clusters of the layer's inputs) train a better base than the dense
FFNs at the same compute a token.** Status: **OPEN** (order 0117). Source: Nick, 2026-12-10 ("450M parameters is good
for an expert trunk, not a generalized one"; "a jukebox that fetch only the needed adapter"; "the base model wrapped
with some kind of moe network (sparse)"); the archive's `trunk_torch` MoE and `experiments/composed_ffn`; Fisher-MoE
(He et al., arXiv 2606.05538). **Test:** 0117's step 2 (a frozen-trunk read on the 8 chosen layers, against their
dense FFNs trained the same way, two seeds) and step 3 (the full continuation from `more_A_stable_end.pt` on arm A's
schedule, read at step 9,071). **Kill:** step 2, no better than the dense FFNs by more than the gap between two seeds;
step 3, a held-out mix above arm A's 2.2489 at step 9,071. Beside H-E25, which picks one expert a turn on the host;
this one picks per token (arm R) or per span of 16 tokens (arm P) inside the trunk.
