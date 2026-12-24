# 0143 — Base-v2 backbone bake-off (GQA, long-range anchors, MinGRU v2, tied head)
status: parked (2026-12-24: the code committed on Nick's word, `fc827d13`; the bake-off not run (Nick, 2026-12-24: "no bake-off"); base-v2 goes on in 0144, behind its guards)
written: 2026-12-19 by Antigravity · approved: 2026-12-19 by Nick · hypothesis: H-D8 (GQA + long-range anchor + MinGRU-v2 + tied head)

## Why
Today's `base450m` trunk leaves significant quality and context length on the table:
1. `262M / 576M` (45.5%) of parameters sit in untied 128k input embeddings and `TopKRetrievalHead(learnable=True)` (`.clone()` prevents sharing).
2. `heads=4` (`head_dim=256`) MHA at `d=1024` has fewer relational circuits and 2× the QKV/KV-cache footprint of GQA (`head_dim=64`, 4:1 Q:KV ratio).
3. Sliding window `W=512` blinds all attention layers to prompts longer than 512 tokens (`0105`).
4. Order `0108` showed removing `RMSNorm` diverges (`highway="both"|"mixer"`), whereas **Arm 3 (`highway="off", conv=4, out_gate="silu"`)** is stable and improves copying (`4.676 -> 3.937`).

This order runs a matched A/B on `token_cache_base` with the existing 128k byte-level BPE (exact apples-to-apples against `0107` / H-D4); digit-split BPE is deferred to a follow-up order.

## Build
- `cubbyllm/model/backbone/gqa_attn.py` (new, `< 230` lines, `__wiring__ = Wiring.WIRED`):
  - `GQAAttnMixer(d, heads, kv_heads, window)` with absolute RoPE, fast `is_causal=True` when `S <= window`, FlexAttention GQA / banded mask when `S > window`, and capture-safe fixed-buffer KV rings (`(B, kv_heads, window, dh)`) from token 1.
  - `is_anchor(attn_rank, anchor_every)` and `make_attn(...)` (returns `_WindowedAttnMixer` unchanged when `kv_heads is None` and `anchor_every <= 0`).
- `cubbyllm/model/backbone/hybrid.py` (net `-5` lines), `cubbyllm/model/backbone/__init__.py`: opt-in `kv_heads`, `anchor_every`, `anchor_window` arguments.
- `cubbyllm/model/vocab/output_head.py`: opt-in `tied_to=emb.core` on `TopKRetrievalHead` (keeps `nn.Embedding` reference so `move_model` preserves weight sharing, yields `iter(())` from `parameters()` to avoid duplicate `AdamW` tensors, defaults step-0 scale to `1/sqrt(d)`, and detaches cleanly in `quantize_()`).
- `cubbyllm/model/build.py`, `validation/train_colab.py`, `validation/exp_needle_recall.py`: wire `CB_CONV`, `CB_OUT_GATE`, `CB_KV_HEADS`, `CB_ANCHOR_EVERY`, `CB_ANCHOR_WINDOW`, `CB_FFN_MULT`, `CB_TIE_EMBED` with exact RNG-order preservation when off and conditional checkpoint `meta` keys.
- `notebooks/_build_base_v2_0143.py` → generated `notebooks/base_v2_0143.ipynb`: 3 arms (`off`, `gqa_anchor`, `v2_tied`) × seeds `0, 1` (`d=512, L=8, B=32, S=1024, 30,000 steps`), needle recall at **`256, 512, 1024, 2048`** tokens, params/KV floats/CPU `step()` ms summary (`summary_0143.json`).
- `tests/model/backbone/test_gqa_anchors_0143.py`: pins flags-off mixer identity, GQA+Anchor `step() == forward()` ring wrapping, capture-safety contract, 50% QKV & KV-ring reduction, whole-model causality, tied-head lifecycle/CE/`AdamW`/`quantize_()`, and notebook JSON validity.

## Acceptance (pre-registered)
- All 7 tests in `tests/model/backbone/test_gqa_anchors_0143.py` and existing backbone/vocab/capture tests pass.
- On Colab A100 (`summary_0143.json`, pending):
  - Gate: `gqa_anchor` or `v2_tied` beats `off` on held-out bpc (or matches within `0.01` bpc while raising `needle_1024` and `needle_2048` recall materially above `off`) with zero NaNs/divergence.
  - Kill: divergence/NaN, or worse held-out bpc (`> +0.02`) and no needle gain at `1024`/`2048`.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, `< 300` lines for new files, net reduction in `hybrid.py`, `__wiring__`, zero local paths, notebook generated via `_build_base_v2_0143.py`).
- Existing 128k BPE (`token_cache_base`) only for apples-to-apples comparison.

## Out of scope
- Digit-split BPE (`0–9`) tokenizer changes (follow-up order after backbone bake-off).
- Running the 6-run Colab A100 training sweep.

## Report
- **Commits:** `fc827d13` (Code A, 2026-12-24, on Nick's word: the files below as they stand)
- **Files:** `cubbyllm/model/backbone/gqa_attn.py`, `cubbyllm/model/backbone/hybrid.py`, `cubbyllm/model/backbone/__init__.py`, `cubbyllm/model/vocab/output_head.py`, `cubbyllm/model/build.py`, `validation/train_colab.py`, `validation/exp_needle_recall.py`, `validation/bench_decode_0143.py`, `validation/logs/base_v2_decode_0143_2026-12-19.json`, `notebooks/_build_base_v2_0143.py`, `notebooks/base_v2_0143.ipynb`, `tests/model/backbone/test_gqa_anchors_0143.py`, `tests/validation/test_smoke_0143.py`
- **Tests:** all 8 tests in `tests/model/backbone/test_gqa_anchors_0143.py` (including `build_model` RNG-order preservation across untied and tied/GQA metas) and all 3 end-to-end subprocess smoke tests in `tests/validation/test_smoke_0143.py` (fresh `train_colab.py` → checkpoint resume → `exp_needle_recall.py` at lengths 16 and 32 across `off`, `gqa_anchor`, and `v2_tied`) passed, along with `test_hybrid.py`, `test_highway_0108.py`, `test_capture_safe_step.py`, `test_mingru_decode.py`, and `test_vocab.py`.
- **Measured** (`validation/logs/base_v2_decode_0143_2026-12-19.json`, 6 CPU threads, batch 1, random weights):

  | shape / arm | total params | trunk params | KV state floats | trunk median ms | model median ms |
  |---|---|---|---|---|---|
  | `bakeoff_512` / `off` | 151,026,192 | 19,676,672 | 1,572,864 | 4.7012 | 15.1760 |
  | `bakeoff_512` / `gqa_anchor` | 149,856,784 (-0.8%) | 18,507,264 (-5.9%) | 786,432 (**-50.0%**) | 4.8481 (+3.1%) | 17.4374 (+14.9%) |
  | `bakeoff_512` / `v2_tied` | 90,612,240 (**-40.0%**) | 24,798,720 (+26.0%) | 786,432 (**-50.0%**) | 6.2394 (+32.7%) | 17.8248 (+17.5%) |
  | `prod_1024` / `base450m` | 576,213,008 | 313,654,272 | 11,534,336 | 66.2277 | — |
  | `prod_1024` / `base_v2_gqa_anchor` | 559,040,528 (-3.0%) | 296,481,792 (-5.5%) | 5,242,880 (**-54.6%**) | 63.3485 (**-4.4%**) | — |
  | `prod_1024` / `base_v2_tied` | 528,631,824 (**-8.3%**) | 397,145,088 (**+26.6%**) | 5,242,880 (**-54.6%**) | 82.9006 (+25.2%) | — |

  At `base450m` scale (`d=1024, L=32`), GQA (`16Q/4KV`) + three `2,048`-token anchor layers cuts KV-ring memory by **54.55%** and runs trunk decode **4.35% faster** on CPU than today's `W=512` MHA; adding tied embeddings with `ffn_mult=3` drops total params by **8.26%** while shifting **+26.62%** more capacity into the trunk. Colab A100 `summary_0143.json` pending.
- **Not verified here:** CUDA FlexAttention GQA path and Triton kernel check on A100.
- **Found on the way:** `cubbyllm/model/backbone/hybrid.py` shrank by 5 lines net.
- **Questions:** none.
