# 0124 — Refusals grouped by what the emitter's state says they ask: 0122 again, on the state 0123 measured
status: in progress (Cowork, 2026-12-10, on Nick's "continue"); taker: Cowork, on `cowork/0124`, the CPU only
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
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
