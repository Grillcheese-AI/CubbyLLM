# 0117 — Experts in the base's FFNs: upcycled where the domains differ, a shared core chosen by Fisher importance, a learned causal router
status: approved (Nick: "yes"); taker: Code B after 0110 (it built 0108's block options in `train_base`), unless Nick names Code A; the Colab runs (steps 2 and 3) wait for Nick's word on units
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes and update papers", to "Should I write the MoE order now, with the Fisher read first, then composed_ffn's router lessons and the archive's balancing?") · hypothesis: H-D9 (new, `docs/hypotheses/06_D_backbone.md`); beside H-E25 (task experts as host-switched seats)

## Why
Nick, 2026-12-10: "450M parameters is good for an expert trunk, not a generalized one", then "a jukebox that fetch only
the needed adapter" and "the base model wrapped with some kind of moe network (sparse)". 0109's continuation is the
pressure in numbers: arm A reached a held-out mix of 2.2489 at step 9,071, as good as today's base (2.2265) and not
better, while entities fell from 3.97 to 1.20 and math from 1.69 to 1.40 in the same 576.3M parameters. The base's
FFNs (SwiGLU of width 2,048 on all 32 layers, 6.29M parameters each, 201.3M in all) are where a sparse layer adds
capacity without adding compute a token.

What is known before building:
- **The archive's `trunk_torch`:** `moe.py` ran MinGRU experts densely (every expert on every token, M times the cost,
  needed there because each recurrent expert carries a state); its group routing and memory read leak the future
  (`group_pool`'s mean and scatter; `HybridBlock`'s read keyed on `x.mean(dim=1)`); its balancing is sound and is
  ported here: Switch's auxiliary loss, DeepSeek-V3's selection bias, an always-on shared expert.
- **The archive's `experiments/composed_ffn`:** composition ties a dense FFN; a learned router recovers planted
  regimes; cluster initialisation helps (steps 4 and 5); a fixed router with detached gates degenerated (step 8);
  step 9 (SimHash buckets, a shared expert, hard top-1) was never recorded (its notebook has no outputs).
- **Fisher-MoE** ("Less is MoE", He et al., arXiv 2606.05538): removing 12 of about 1.35M routed-FFN intermediate
  dimensions collapses GSM8K, and Fisher importance ranks dimensions better than activation, router or magnitude
  scores. So the order starts by measuring which dimensions each of our domains needs, before choosing anything.
- **Not used:** the archive's DSelect-k gate (`cubemind/moe_gate.py`, from Google Research's Keras layer) computes
  every expert until its gates turn binary, E times the FFN's cost while training.

- **What it brings:** about 2.5 times the FFN parameters on the chosen layers at the same compute a token, experts that
  start exactly equal to the trained base (nothing lost at step 0), and, with the span arm, one expert's weights per
  16 tokens, which is what a jukebox that fetches only the needed expert would need later.
- **Over a conventional model:** MoE LLMs are trained sparse from scratch at a scale this lab does not have; here the
  experts are carved from a trained 576M base, only on the layers where its domains measurably differ, around a shared
  core of the dimensions every domain needs, and a test pins that no token's routing sees the future.
- **In plain words:** each chosen layer keeps one common part every word goes through and gets four specialist parts,
  of which each word uses one, so Cubby holds more knowledge for the same work per word.

## Build
1. **The Fisher read** (`validation/exp_0117_fisher.py`, STANDALONE, no training). Load `more_A_stable_end.pt` (step
   7,360; `validation/probe_model.load_model`). On every layer, for each intermediate dimension j of the SwiGLU
   (`a = silu(g(x)) * u(x)`), each domain's importance `F_d(l, j)` = the mean over its tokens of `(a_j * dL/da_j)^2`
   (the diagonal Fisher of a mask on j); the taker checks this against Fisher-MoE's definition and computes both if
   they differ. Domains: math, entities, chat, convs, and the rest of the mix, 64 training windows of 512 tokens each
   (never the held-out tails), on the CPU at 6 threads or the card through grilly2 if its backward covers the model.
   Report per layer: the mean pairwise Jensen-Shannon divergence between the domains' normalised profiles, and the
   overlap of their top 10%. **The ablation:** zero each domain's 12 most important dimensions (model-wide, by its own
   F) and read every domain's loss on 16 other training windows, against 12 random dimensions (3 seeds).
2. **The decision, pre-registered:** experts go on the **8 layers with the largest divergence** (if the largest is
   within 10% of the smallest, layers 3, 7, 11, ..., 31). On each, the **shared core** is the 1,024 dimensions with
   the best worst rank across the domains; the other 1,024 are copied into **4 routed experts**.
3. **The layer** (`cubbyllm/model/backbone/moe_ffn.py`, WIRED through `train_base` and `build_model`): a shared SwiGLU
   of width 1,024 and 4 routed SwiGLUs of width 1,024, so a token computes 2,048 dimensions as the dense FFN does.
   `y = shared(x) + (p_k / stopgrad(p_k)) * E_k(x)`, `p = softmax(W x)`, k chosen by `argmax(W x + b)`: the factor is
   exactly 1 in the forward pass and carries the router's gradient (composed_ffn's step 8 detached it). `b` is
   DeepSeek-V3's per-expert bias, not trained by the gradient: after each step `b_e += 0.001 * sign(mean load - load_e)`
   (the archive's PID form only if this oscillates, reported). Switch's auxiliary loss `0.01 * E * sum_e f_e * P_e` is
   added to the LM loss. Hard top-1 in training, evaluation and decode alike; no capacity factor, no dropped tokens.
4. **The router's start:** `W` (4 x 1,024) from k-means (K = 4, cosine, seeded) of the layer's FFN inputs on training
   windows of all domains, rows the unit centroids times a scale the taker chooses so the median top probability on
   those windows is between 0.4 and 0.8 (stated).
5. **Upcycling** (`validation/moe_upcycle.py --ckpt ... --fisher ... --out ...`): the dense checkpoint split as in 2,
   with `"moe"` in its meta so `build_model` and `load_model` rebuild it. **Test:** its logits equal the dense
   checkpoint's under any routing (max abs difference at most 1e-4 in fp32, 4 windows).
6. **Arms** (the router only differs): **R**, a token's expert from its own input; **P**, one expert per span of 16
   tokens, chosen by the router at the token before the span (span 0 at token 0), carried in the layer's decode
   state; **H** (optional, run only if the units allow), composed_ffn's step 9 finished: 8 random hyperplanes on x
   give 256 buckets, a learned table of 256 x 4 logits, the same output rule and balancing. Control **D**: the same 8
   layers' dense FFNs trained, two seeds.
7. **The whole-model causality test** (`tests/test_causality_whole_model.py`): for D, R, P and H, change every token
   after position t; the logits at positions up to t are unchanged (max abs difference at most 1e-5 in fp32), t at 5
   places including either side of a span boundary; and token-by-token decode with the carried state equals the
   parallel forward on 64 tokens (at most 1e-4). Today only 0108's conv and the spatial link have such a test.
8. **Step 2, the short read** (Colab, after Nick's word on units): from the upcycled checkpoint, the trunk, embedding,
   head and other FFNs frozen (a `train_base` option if it has none), 1,000 steps for each arm at a quarter of 0109's
   batch, 0109's final shares (`CB_SHARE_JSON` as Nick set it), the same data order, 0109's stable LR with the last 20%
   decayed. A 20-step timing first; the estimate in units goes to Nick before the runs.
9. **Step 3, the full read** (Colab, only after step 2's gate and Nick's word): the best of R and P from
   `more_A_stable_end.pt`, everything trained, on arm A's shortened schedule (`CB_STEPS` 9,201, its decay start and
   shares), read at step 9,071. About 1,711 steps; at arm A's 4.03 s a step that is 1.9 hours, about 25 units at 13.1
   an hour, before the MoE's own overhead (measured in step 2).
10. Logs: numbers only (`validation/logs/`). Checkpoints off the repo; nothing served.

## Acceptance (pre-registered)
- **Step 1:** reported, and it decides the layers and the shared core by the rule in Build 2; no gate.
- **Step 2 gate:** R or P has a held-out mix (`train_base`'s `evaluate`, `token_cache_c3`'s 13 tails, the same windows
  for every arm) below the better D seed by more than the gap between the two D seeds and by at least 0.005; on every
  expert layer each expert takes between 5% and 60% of the held-out tokens; the causality test passes for that arm.
- **Step 2 kill:** neither R nor P beats D by more than the seed gap: experts in the FFNs do not pay at this scale with
  the trunk frozen, and step 3 is not run.
- **Step 3 gate:** the held-out mix at step 9,071 at most 2.2265 (today's base; dense arm A had 2.2489 at the same step
  and schedule), `copy` at most 1.255, the era probe at least 918 of 1,000.
- **Step 3 kill:** the mix above 2.2489.
- **Reported, not gated:** per-shard mix; each shard's share of tokens per expert per layer (is there a math expert?);
  router entropy and loads over training; tokens a second against D; the ablation of step 1; arm H if run; 0109's
  reads on the step-3 checkpoint by torch on the CPU at 6 threads (math 100, arm A 12; if_follow, arm A 40 of 115; the
  era probe, arm A 977), and 16 greedy completions, the same prompts on arm A and the MoE base.

## Constraints
- Rules in `CLAUDE.md` hold. The held-out tails are read only for the gates; the Fisher read, k-means and every choice
  use training windows. Nothing served changes; the export, the seats and the card are untouched.
- The archive's code is not ported, except the balancing's arithmetic (credited in the module's docstring); its group
  routing and memory read leak the future (above).
- Colab units are Nick's call at each step; CPU work at most 6 threads; say so in the inbox before a long card run.

## Out of scope
- A grilly2 MoE layer and its speed on the card (measured there, not assumed: Near-Free Parallelism, He et al., arXiv
  2605.30851, finds the idle-compute intuition over-predicts by up to 23 times); fetching experts on demand (the
  jukebox); recurrent experts; looped experts (LoopMoE, Chen et al., arXiv 2606.04438); Hebbian growth of experts;
  H-E25's host-switched seats. Each is an order of its own if step 3 passes.

## Sources
Fisher-MoE, He et al., arXiv 2606.05538; Switch Transformers, Fedus et al., arXiv 2101.03961; sparse upcycling,
Komatsuzaki et al., arXiv 2212.05055; MoEfication, Zhang et al., arXiv 2110.01786; DeepSeekMoE (shared experts),
arXiv 2401.06066; DeepSeek-V3 (bias balancing without an auxiliary loss), arXiv 2412.19437; Branch-Train-MiX,
Sukhbaatar et al., arXiv 2403.07816; the archive's `trunk_torch` and `experiments/composed_ffn`.

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
