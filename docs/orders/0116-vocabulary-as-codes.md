# 0116 — The vocabulary as product-quantized codes: the trained base's embedding and head, compressed, no training
status: in progress (Cowork, 2026-12-09, on Nick's "ok lets open the other tasks too"; approved earlier: "yes"); taker: Cowork, on `cowork/0116`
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
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
