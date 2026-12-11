# 0124 — Refusals grouped by what the emitter's state says they ask: 0122 again, on the state 0123 measured
status: review (Cowork, 2026-12-10: killed by the line, count found, superlative and comparative split into pure groups; merging waits for Nick); taker: Cowork, on `cowork/0124`
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("continue", to 0123's question: merge, record H-A18,
write the regrouping as 0124) · hypothesis: H-A19 (new, `docs/hypotheses/03_A_memory_and_forgetting.md`); after H-A17, H-A18

## Why
0122 grouped refusals by the served word table's codes and found none of the planted forms. 0123 then measured the
programs seat's state: a probe tells comparative, superlative and count questions apart at AUROC 0.98 to 0.99 on
categories it never saw (`validation/logs/exp_0123_read_2026-12-10.json`). With labels, though, the word codes do
nearly as well (0.966 to 0.990). So the form was always in the codes, and 0122 failed at its grouping, which follows
names and topic when it has no labels. This order runs 0122's grouping again on the state, which needs no card time
because every state is stored. It also fixes a confound in 0122's line: 0122's background holds the same forms (544
of its refusals say "how many"), so even a perfect grouping of count questions could not reach a purity of 0.8.
- **What it brings:** if it works, Cubby sorts what it can't answer by the kind of question, with no labels, and
  each sort becomes a candidate gap for 0049's loop.
- **Over a conventional model:** failure analysis in LLMs usually means people or another model reading
  transcripts; here the model's own state proposes the groups, and the VM still decides what counts as a failure.
- **In plain words:** we check whether Cubby can sort the questions it couldn't answer by what they ask, without
  anyone labelling them.

## Build
1. **The turns:** 0122's set, with the states 0123 stored (`<data>/probe_0123/`, mean pooling as 0123 chose):
   - the planted turns: the 1,200 Mintaka questions, all refused;
   - the background: 0054's 10,492 refused turns, with 0122's dev and gate split by id hash.
2. **The background without the planted forms (the primary read):** every background turn matching a broad form rule
   is removed. The rule is: "how many", "number of", "most", "least", "more", "less", "fewer", any word ending in
   "-est" (which removes "west" and "interest" as well), "-er than", "first", "last". Removing too many only shrinks
   the background; removing too few would leave the confound. The count removed is reported. The unfiltered
   background is read too, as a secondary read, so it can be compared with 0122.
3. **The vector:** the state centred by the dev turns' mean (all dev turns, no labels), then unit length.
   Standardising each dimension on dev is the other choice. The two are chosen on dev.
4. **The grouping:** 0122's `Grouper` unchanged (centroid and margin, groups of 20, the lapse window). The grid is
   chosen on dev by 0122's rule:
   - threshold 0.3, 0.4, 0.5, 0.6 or 0.7 (the state's own range, set before the read);
   - margin 0 or 0.02;
   - window 2,000 or 5,000.
5. **Baseline:** the same pipeline and grid on 0122's word codes, on the same filtered background.
6. `validation/exp_0124_state_groups.py` (STANDALONE), reusing 0122's and 0123's code. Its log
   `validation/logs/exp_0124_<date>.json` holds numbers only; the groups' descriptions stay off the repo.

## Acceptance (pre-registered; written before any grouping on the state)
- **Line** (gate, filtered background): each of comparative, superlative and count has one group holding at least
  70% of its refused gate turns at a purity of at least 0.8 (0122's line).
- **Noise control** (unambiguous this time): the grouper runs on the gate's filtered background turns twice. One run
  uses the real states; the other permutes each dimension across turns independently, which keeps every value's
  distribution and breaks the structure. **Kill** if the permuted run forms at least half as many groups as the real
  one, or if a planted type is not found by the line.
- **What each outcome decides** (each next step is its own order, on Nick's word):
  - Line met: the state's groups become 0049's candidate keys for refusals with no program, and 0049's probe decides
    which of them are gaps.
  - Killed: grouping without labels is dropped. The gap key becomes supervised: a small set of form probes like
    0123's, trained on Mintaka's labels, or the VM's own trace.
- **Reported:**
  - the unfiltered read (0122's setting) on the state and on the word codes;
  - for count on the unfiltered background, the share of its best group whose background turns say "how many" or
    "number of";
  - the word-code baseline on the filtered background;
  - each group's size, refusal codes and planted types (descriptions off the repo);
  - the time of each read.

## Constraints
- Rules in `CLAUDE.md` hold. No card time: the states are read from 0123's files. Nothing trains or serves.
- Question text stays off the repo; logs hold numbers only.

## Out of scope
- Wiring groups into 0049 (the next order if the line is met), new states (the host's annotated prompt), and
  0049's T1 night.

## Report
- **Commits:** `169da49` (the script and tests, before any grouping on the state) and this one, on `cowork/0124`
  (local, not pushed).
- **Files:**
  - `validation/exp_0124_state_groups.py` (STANDALONE) and `tests/test_exp_0124_state_groups.py`;
  - the log `validation/logs/exp_0124_2026-12-10.json` (numbers only);
  - the groups' codes and types, off the repo: `<data>/selfimprove/groups_0124_2026-12-10.json`.
- **Tests:** 3 new, which pin the form rule, the noise control and the centring. With 0122's tests: 9 passed.
- **Measured** (the CPU; no card time):
  - **The form rule** removed 2,087 of the 10,492 background turns, leaving 8,405 beside the 1,200 planted ones.
  - **Chosen on dev:** standardised states, threshold 0.3, margin 0, window 5,000. Standardising beat centring: the
    best centred setting reached a mean share of 0.137 on dev, the best standardised one 0.275.
  - **Gate, the state** (each type's best group: its share of the type's refused turns, its purity, its size):

    | Type | Share | Purity | Size | Found |
    |---|---|---|---|---|
    | count | 82.0% | 1.0 | 168 | **yes** |
    | superlative | 32.2% | 0.89 | 76 | no |
    | comparative | 27.5% | 0.93 | 61 | no |

    There were 52 groups, and none lapsed.
  - **Noise control:** the permuted background formed 0 groups, against 47 real ones, so the control does not
    fire.
  - **Line: not met. Kill: hit** (superlative and comparative not found). H-A19 is falsified as stated.
  - **Baseline, the word codes** (same filtered set; threshold 0.2, margin 0, window 5,000, chosen on dev):

    | Type | Share | Purity | Size | Found |
    |---|---|---|---|---|
    | count | 79.5% | 0.95 | 172 | yes |
    | superlative | 14.2% | 0.91 | 33 | no |
    | comparative | 12.6% | 1.0 | 26 | no |

  - **The unfiltered read** (0122's setting, on the state):
    - count's best group holds 204 turns; 57 of them are background, and 56 of those say "how many" or "number of".
      So count misses the line at purity 0.8 only because the background asks count questions too;
    - superlative's best group holds 28.4% (purity 0.83), comparative's 29.0% (purity 0.94).
- **Not verified here:** whether these groups are gaps (0049's probe; Colab), and grouping on the host's annotated
  prompt.
- **Found on the way:**
  - **The groups are pure, but superlative and comparative are split.** On the gate:
    - comparative has two groups made of almost nothing else, 57 of 61 and 40 of 40: 97 of its 207 refused turns
      (47%);
    - superlative has three groups it leads: 68 of 76, 46 of 74 and 43 of 75: 157 of 211 (74%), at purities from
      0.57 to 0.89.
    
    A one-group line can't see this. A type that splits into several pure groups still gives 0049 several
    candidates, one per sub-form. That isn't tested here, and isn't claimed.
  - **Most of 0122's failure on count was the confound, not the codes:** with the same forms removed from the
    background, the word codes find count as well (79.5% at purity 0.95). The state's advantage is on superlative
    and comparative: 32% against 14%, and 28% against 13%.
  - **The permuted control formed no groups at all,** where 0122's shuffled words formed 11. On the state, a group
    existing does mean something.
- **Questions:**
  - Merge `cowork/0124`, and record H-A19 as falsified (the one-group line)?
  - The order's kill points to supervised keys (Nick: "Both"): order 0126.
