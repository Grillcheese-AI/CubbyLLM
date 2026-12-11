# 0126 — Refusals keyed by their form: supervised form probes as 0049's key for refusals with no program
status: in progress (Cowork, 2026-12-10, on Nick's "Both": the supervised gap order once 0124's fail was confirmed); taker: Cowork, on `cowork/0126`, the CPU only
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("Both") · hypothesis: H-A20 (new, `docs/hypotheses/03_A_memory_and_forgetting.md`); after H-A17, H-A18, H-A19

## Why
0049's gap finder keys a failure by the program the trunk wrote, so every refusal with no program shares one key
(0122). Three reads since then:
- grouping the refusals without labels fails, both on the word codes (0122) and on the programs seat's state (0124);
- on the state, the groups are pure but split: count lands in one group (82.0% at purity 1.0), while superlative
  and comparative spread over several;
- with labels, a linear probe on the same state tells the forms apart at an AUROC of 0.98 to 0.99 on categories it
  never trained on (0123).

0124's kill named the next step: a supervised key. Each refusal with no program is keyed by the form a probe reads
in the emitter's state, out of Mintaka's nine types or none.
- **What it brings:** the self-improvement loop finally sees the refusals it was blind to, sorted by the kind of
  question, each kind a candidate gap with a name.
- **Over a conventional model:** an LLM's failures are sorted afterwards by people or by a judge model. Here, a
  small probe on Cubby's own state names the kind of question on the spot, and only the VM decides what failed.
- **In plain words:** when Cubby can't answer, it files the question under what kind of question it was, so it
  knows what to practise.

## Build
1. **The probes:** one linear probe per Mintaka type (nine), one against the rest, on 0123's stored states (mean
   pooling, standardised, C 0.01, as 0123 chose). They are trained on Mintaka train minus 0122's 1,200 planted
   questions. A turn's form is the type whose probe scores highest, if that score clears the type's threshold, and
   `none` otherwise. Each threshold lets through 1% of the other types on Mintaka's two gate categories (0123's
   books and politics, not trained on).
2. **The key:** `form:<type>` for a refused turn with no program. A turn with a program keeps 0049's signature.
3. `cubbyllm/selfimprove/forms.py` (STANDALONE): loads the probes, keys a state, and hands off to the ledger in
   the shape 0049's `GapFinder` takes (as `Grouper.failures` does).
4. `validation/exp_0126_form_keys.py` (STANDALONE): the read below. Its log holds numbers only.

## Acceptance (pre-registered; written before any probe is fit for this order)
- **Line** (0124's filtered set, the gate split): each of comparative, superlative and count has its own key holding
  at least 70% of its refused gate turns, at a purity of at least 0.8 among the turns given that key (0122's line,
  read on keys).
- **Kill:** any of the three under the line.
- **Reported:**
  - the unfiltered set (0122's), and for count, how many of its background members say "how many" or "number of";
  - how many of the 10,492 background refusals each key takes, and the share keyed `none`;
  - the keys that reach 0049's `min_failures` (20) on the background alone, which are the candidates Cubby's real
    refusals would put forward;
  - the time a turn.

## Constraints
- Rules in `CLAUDE.md` hold. No card time (0123's states). Nothing trains the seat or serves.
- Question text stays off the repo.

## Out of scope
- 0049's probe on the keys (Colab), keys from the host's annotated prompt, and Cubby's mood (order 0127).

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
