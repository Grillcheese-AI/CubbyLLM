# 0126 — Refusals keyed by their form: supervised form probes as 0049's key for refusals with no program
status: review (Cowork, 2026-12-10: killed by count, held back by its own 1% threshold; comparative and superlative found; merging waits for Nick); taker: Cowork, on `cowork/0126`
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
- **Commits:** `2f24167` (the module, the script and the tests, before any probe was fit) and this one, on
  `cowork/0126` (local, not pushed).
- **Files:**
  - `cubbyllm/selfimprove/forms.py` (STANDALONE: `FormKeys`);
  - `validation/exp_0126_form_keys.py`;
  - `tests/test_selfimprove_forms_0126.py`;
  - the log `validation/logs/exp_0126_2026-12-10.json` (numbers only).
- **Tests:** 3 new, all pass:
  - a probe keys a turn only past its own threshold;
  - `GapFinder` takes the keys, with `form:none` left out;
  - the thresholds let through the share asked.

  With 0049's tests: 11 passed.
- **One reading of the order, written down here:** the order says the probes train on "Mintaka train minus the
  planted", and that the thresholds are set on the gate categories "not trained on". The probes were fit on the six
  dev categories (without the planted questions), and the thresholds were set on books and politics (likewise
  without them), so the categories that set the thresholds were never trained on.
- **Measured** (the CPU; 0123's states; probes C 0.01):
  - **Gate, the filtered set** (each type's share keyed as itself; the key's purity; the key's size):

    | Type | Share | Purity | Key size | Found |
    |---|---|---|---|---|
    | comparative | 89.4% | 0.974 | 190 | **yes** |
    | superlative | 79.6% | 0.994 | 169 | **yes** |
    | count | 31.2% | 1.0 | 64 | no |

  - **Line: not met. Kill: hit** (count). H-A20 is falsified as stated.
  - **Unfiltered:** comparative 89.4% (purity 0.949) and superlative 79.6% (0.939). Count stays at 31.2% (0.853),
    and all 11 background turns in the count key say "how many" or "number of".
  - **All 10,492 background refusals, by key:**

    | Key | Turns |
    |---|---|
    | `none` | 4,946 (47.1%) |
    | generic | 3,478 |
    | multihop | 1,003 |
    | intersection | 755 |
    | ordinal | 118 |
    | difference | 115 |
    | comparative | 29 |
    | count | 17 |
    | yesno | 16 |
    | superlative | 15 |

    The keys with 20 or more, which are the candidates 0049 would see, are comparative, difference, generic,
    intersection, multihop and ordinal.
  - **Time:** the probes take 0.0265 ms a turn on stored states (see the log; the state itself is 0123's ~52-62 ms on
    the card).
- **Not verified here:** whether any key is a gap (0049's probe; Colab), and keys from the host's annotated prompt.
- **Found on the way:**
  - **Count was held back by its own threshold, not by the state.** A look after the read (descriptive, not a
    re-score):
    - 182 of the 205 gate count turns have count as their best probe (88.8%), but only 64 clear count's threshold;
    - on the categories that set it, 74 of 245 count questions clear it;
    - count's probe scores a few questions of other types very high, so letting 1% of them through puts the bar
      above most count questions.
    
    The rule the order set (the best probe, past a 1%-of-others bar) is what failed for count. Counted by the best
    probe alone, the purity was not computed, and nothing here claims it.
  - **What Cubby's real refusals are, by form:** nearly half carry no form, a third are generic single questions,
    and a fifth are multi-hop, intersection, difference or ordinal questions. Few are comparative, superlative or
    count. Most of what Cubby refuses is single facts it lacks, not a question shape it can't write.
  - **Against 0124's grouping:** with labels to learn from, the keys find comparative (89.4%) and superlative
    (79.6%), which the grouping without labels split; and the grouping found count (82.0%), which these keys missed.
- **Questions:**
  - Merge `cowork/0126`, and record H-A20 as falsified as stated (count)?
  - A next read, if Nick wants it, needs the threshold rule chosen before it runs, on turns not yet read. The gate
    has now been read once with this rule.
