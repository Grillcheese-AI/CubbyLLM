# 0116 — The vocabulary as product-quantized codes: the trained base's embedding and head, compressed, no training
status: done (Cowork, 2026-12-10: the kill line hit, both matrices at M = 32 read 15.5218 against the dense 2.2263; merged on Nick's "yes and lets not compress": no fine-tune of the centroids, the vocabulary stays dense)
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes", after the review of the archive's `embedding/gnsc/gnsc_experimental.py`) · hypothesis: H-C (the vocabulary's cost; with 0050 and 0068's shortlist)

## Why
The base's embedding table and output head (`HybridEmbedding.core` and `TopKRetrievalHead`, each 128,000 x 1,024)
are 262M of its 576.3M parameters, and the head is about 131M multiply-adds a decoded token (Nick, 2026-11-12: the real
cost of a large vocabulary is out-of-memory in training). The archive's GNSC prototype built each token's vector from 8
shared codebooks of 4,096 entries (product quantization), about 4.2M parameters for any vocabulary. Its hashed codes
cannot work as written: `(id * prime) % 4096` with odd primes depends only on `id % 4096`, so tokens 4,096 apart share
their vector in all 8 codebooks (at most 4,096 distinct embeddings; about 31 tokens each at 128k).

This order tests the version that can work on the base we have: **learned codes**. In each of M slices of the
trained matrices, k-means finds K centroids and every token keeps the index of its nearest one; its vector is the
concatenation of its M centroids. Nothing is trained, so the read says directly what the trained base loses.
- **What it brings:** the base's two largest matrices about 30 times smaller and its output head about 25 times
  cheaper a token (every token still scored, the softmax exact), room for a bigger trunk or more experts in the
  same memory, and a head that no longer runs training out of memory.
- **Over a conventional model:** a standard LLM stores a full row per token twice; here each word is assembled from a
  small shared kit, and the kit, not the vocabulary, sets the cost.
- **In plain words:** instead of memorising a separate fingerprint for every word, Cubby builds each word's fingerprint
  from a small set of shared parts, so the dictionary takes a fraction of the memory and choosing the next word is much
  faster.

## Build
1. `validation/exp_0116_pq_vocab.py` (STANDALONE): load `base450m_cont_final.pt` (`validation/probe_model.load_model`),
   take the embedding table and the head's matrix, and for each (M, K) in **(8, 4096), (16, 4096), (32, 4096)**: k-means
   per slice (seeded; the card through `cubbyllm/ops/` or numpy, at most 6 CPU threads), the codes (128,000 x M indices)
   and centroids (M x K x 1,024/M), and the reconstructed matrices. Three arms each: the embedding alone, the head
   alone, both.
2. **The read:** `train_base`'s `evaluate` on `token_cache_c3`'s 13 held-out tails (byte for byte the earlier caches',
   so comparable to 2.2265), the same windows for every arm; and the in-context copy read.
3. **Choosing M without reading the gate's windows:** M is chosen on other windows of the same tails (a dev read, its
   own seed); the gate's read runs once per arm.
4. **The head's speed** (`cubbyllm/ops/grilly_pq_head.py`, STANDALONE): on the card, logits as the sum over slices of
   each slice's centroid scores gathered by the codes, against the dense head (`F.linear`), at batch 1 and 32, the
   median of 100 calls each; equal logits to the dense head over the reconstructed matrix (a test pins it).
5. Logs: numbers only. The codes and centroids off the repo; no export served.

## Acceptance (pre-registered)
- **Gate (both matrices, the chosen M):** held-out mix at most 2.2265 + 0.03 (0109's "as good" band), copy at most
  1.255.
- **Kill:** at M = 32 the mix is more than 0.10 above 2.2265: product codes cost the trained base too much without
  training, and the next step is a short fine-tune of the centroids, not this order.
- **Reported, not gated:** each (M, K) and arm's mix and per source; the reconstruction error (relative, per matrix);
  memory (parameters and bytes, before and after); the head's time against the dense head; 16 greedy completions, the
  same prompts on the dense and the compressed base.

## Constraints
- Rules in `CLAUDE.md` hold. Nothing served changes; the base export and its seats are untouched.
- The archive's hashed codes and byte-patch tokenizer are not used (the hash collides as above; the tokenizer turns
  unseen words into `<unk>`).

## Out of scope
- Training with codes (a fine-tune of the centroids, or a base trained with them), a grilly2 serving kernel and its
  export format, the input tokenizer; each is an order of its own if the gate passes.

## Report
Cowork, 2026-12-10 (built as 0111 to 0113 were, on Nick's word).
- **Commits:** on `cowork/0116` (from master `e9357dd`), not pushed: the build, then this report and the logs.
- **Files:**
  - `validation/exp_0116_pq_vocab.py` (STANDALONE): `codes` (k-means per slice, numpy, 6 threads), `read` (`train_base`'s
    `evaluate` on the gate's windows, and a dev read on other windows of the same tails, half a spacing after each),
    `speed` (the head as codes on the card).
  - `cubbyllm/ops/grilly_pq_head.py` (STANDALONE): the head as codes in torch's API, grilly2 by default; `time_heads`.
  - `tests/ops/test_pq_head_0116.py` (3): its logits equal the dense head's over the rebuilt matrix, on torch and on the
    card; k-means rebuilds a matrix of few distinct rows. They pass, with the guard, package and local-path tests.
  - Logs: `validation/logs/exp_0116_codes_2026-12-10.json`, `exp_0116_read_2026-12-10.json`,
    `exp_0116_speed_2026-12-10.json`. Codes, centroids and the completions' text: `$CUBBY_MODELS/pq_0116/`, off the repo.
- **The codes** (`base450m_cont_final.pt`; each matrix 128,000 x 1,024; K 4,096; 20 Lloyd steps from seeded rows):

  | M | embedding: relative error | head: relative error | bytes, smaller by |
  |---:|---:|---:|---:|
  | 8 | 0.9229 | 0.6682 | 27.85 x |
  | 16 | 0.8659 | 0.6309 | 25.12 x |
  | 32 | 0.7659 | 0.5604 | 21.0 x |

- **The read** (CPU, fp32, 6 threads, about 7 minutes an arm; the 13 sources' mix by today's weights, as 0109 reads it):
  - **The dense base reads 2.2263 here,** against 2.2265 on the A100 in 0109, so the windows and the mix are the same.
  - **Dev read:** dense 2.3129; `both` at M 8, 16, 32: 33.5522, 31.5996, 15.1236. No M is within 0.03, so M = 32 by the
    order's rule.

  | arm (gate windows) | M 8 | M 16 | M 32 |
  |---|---:|---:|---:|
  | embedding only | 33.6058 | 31.0277 | 10.8762 |
  | head only | 7.7056 | 7.2144 | 6.6004 |
  | both | 33.5448 | 31.2305 | 15.5218 |
  | copy, both (dense 1.153) | 20.1896 | 21.5083 | 24.2766 |

  - **Gate: not met. Kill: hit** (at M = 32 the mix is 13.30 above 2.2265, where the line is 0.10). Copy fails too.
  - The embedding is the larger loss: its rows barely compress (the error is still 77% of the matrix's norm at M = 32), and with them
    the model goes past a uniform guess (ln 128,000 is 11.76) to confidently wrong. The head alone costs 4.4 at M = 32.
  - **16 greedy completions** (no penalties): the dense base completes "The capital of France is" with "Paris."; at
    M = 32 with both matrices every completion is broken text or repeats ("or or or", "appropriateness").
- **The head's speed on the card** (grilly2; logits equal the rebuilt matrix's to 1e-6; the median of 100 calls; no
  other session's process was busy, the card itself not checked idle):

  | M | batch 1: codes / dense ms | speed | batch 32: codes / dense ms | speed |
  |---:|---:|---:|---:|---:|
  | 8 | 1.034 / 1.602 | 1.55 x | 31.996 / 19.591 | 0.61 x |
  | 16 | 1.097 / 1.616 | 1.47 x | 33.728 / 19.098 | 0.57 x |
  | 32 | 1.208 / 1.751 | 1.45 x | 36.827 / 19.298 | 0.52 x |

  The order's "about 25 times cheaper" counted multiply-adds; on the card the gather of 128,000 x M scores dominates,
  so the head is 1.5 times faster at batch 1 and slower at batch 32.
- **Not verified here:** a fine-tune of the centroids (the kill's next step, out of this order's scope); the head as
  codes inside a served decode step.
- **Found on the way:** the local CPU read reproduces the A100's 2.2265 to 0.0002, so held-out reads of the base can
  run at home (about 7 minutes a read).
- **Questions:** the kill says the next step is a short fine-tune of the centroids with the trunk frozen. Is that worth
  an order, given that the head was only 1.5 times faster at batch 1 on the card?
