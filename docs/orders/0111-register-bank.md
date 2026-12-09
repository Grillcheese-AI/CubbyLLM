# 0111 — A register bank that teaches itself tone: competitive Hebbian assemblies over word and sentence codes, against plain controls
status: in progress (Cowork, coding at Nick's request, 2026-12-08; branch `cowork/0111`)
written: 2026-12-08 by Cowork · approved: 2026-12-08 by Nick ("now I wanted to add tone detection ... I think it sounds like a good idea", a design he got from Gemini; then "you can code it too while A and B are busy") · taker: Cowork (CLAUDE.md gives library code to Claude Code; Nick asked Cowork to build this one while both sessions are busy) · hypothesis: H-S14 (added with this order)

## Why
Nick wants tone detection without word lists. The design he brought: a self-organizing bank of 1,024 units over the
word codes, where words that keep appearing together claim the same few units (top-k competition), the synapses grow
by Oja's rule (bounded), and each unit's threshold drifts so that none hogs every input and none stays silent
(homeostasis). A war novel's words and a romance's would end up on different assemblies; the bank's activity would
then steer the trunk.

Read the same day (Cowork, with Nick):
- **It finds clusters, not tones.** Nothing names an assembly; a labelled set and a small readout do.
- **The code as given is not spiking** (no GIF, no time constant), so its "slow decay keeps the genre on" is not in it;
  a spiking arm is built beside it. After 0097 (the dense controls routed as well as the spikes), every arm is read
  against the plainest equivalents: the same bank not learning, online k-means, and the input codes themselves.
- **A bag of words misses phrasing.** The `ear` (`affect/ear.py`) codes a sentence as its words, its word pairs in
  order (negation folded in) and letter trigrams, in English, French and Québécois; it is the second input.
- **Corrections to the design's facts:** the served word codes (`worlds.fast_words`, the table v4) are mostly dense
  (the table vector blended with a one-hot signal code; an unseen word gets the signal code alone, 80 of 10,240
  entries), not 16 to 64 active entries; there is no reserved slice of 0097's 8,192 neurons; a Python loop a word is
  replaced by small batches with one update each.
- **Learning from users** would drift, could be steered on purpose and keeps something of people's style: here the
  bank learns only from Cubby's own reading; user turns are out of scope.
- **Steering the trunk comes last:** a text line first (like the mood line), the vector only through 0110's step 2.

- **What it brings:** Cubby picks up the register and tone of what it reads, with a learned sense instead of a word
  list, and you can see which assembly fired for a text.
- **Over a conventional model:** a conventional model infers tone implicitly and cannot show it; here a small set of
  assemblies forms from Cubby's own reading, kept stable by competition and homeostasis, and is read by rule.
- **In plain words:** Cubby develops a feel for whether something sounds like a lab paper, a contract, a chat or a
  story, by noticing which words show up together.

## Build (Cowork)
1. `cubbyllm/snn/register_bank.py` (STANDALONE, numpy): the bank (k winners of n units, Oja's rule, homeostatic
   thresholds), its spiking form (0053's GIF with a slow time constant, the membrane carried through a text, the k
   largest spike counts winning), online k-means, and the fixed (not learning) form of each.
2. `validation/exp_0111_register.py`: the streams, the arms, the reads; numbers only in
   `validation/logs/exp_0111_register_<date>.json`.
3. `tests/snn/test_register_bank_0111.py`.

## The read (CPU, at most 4 threads)
- **Registers (labels: where a text comes from):** documents of about 200 tokens from the pinned cache's held-out tails
  (never trained by any base): arxiv, books, fineweb_edu, nemotron_code, nemotron_legal, nemotron_qa, wiki_full; and
  people's casual lines (Topical-Chat's train user lines) and social comments (GoEmotions' train comments). Each
  register's documents split three ways: the stream the bank learns from, the readout's fit, the test.
- **Tone (labels: GoEmotions' emotions grouped into Ekman's six and neutral, single-label comments):** the same split.
- **Inputs:** W (the served word codes, one step a word) and E (the `ear`'s sentence codes, one step a sentence).
- **Arms:** `bank`, `bank-fixed`, `spiking`, `kmeans`, and `raw` (the mean input code, no bank). A text's
  representation is its mean unit activity; the readout is nearest class mean (cosine) on the fit split.
- **Retention:** the bank learns four registers, the readout is fit, then it learns the other five; the first four's
  test documents are read again with the old readout (the drop), and their representations' cosine to before (drift).
- **Lines, fixed here:**
  - **Learning matters:** `bank` at least 5 points over `bank-fixed` on registers (W or E).
  - **Nothing lost:** `bank` within 3 points of `raw` on registers, with 1,024 units against the input's 8,192 or
    10,240 dimensions.
  - **It keeps what it learned:** the first four registers drop at most 5 points after the other five.
    **Kill:** more than 20.
  - **Healthy units:** at least 90% of the units win at least once; none wins more than 10% of the steps.
  - **The spikes' own line:** `spiking` at least `bank` − 1; else the Report says plainly the spikes add nothing.
  - **Reported:** `kmeans` beside `bank` (competition alone, without Oja or homeostasis), tone accuracy by arm, the
    cost a word and a sentence.

## Constraints
- Nothing reaches the serving path. No user turn is learned from. No download: every text is already local.
- Under 300 lines a file, `__wiring__`, tests pin the claims. No text in a committed log.

## Out of scope
- The talk context's tone line and the injection (0110's step 2): orders of their own, on this read.
- Fiction genres by work (war, romance): the worlds' fiction metadata has no genre field yet.

## Report
<!-- filled in by the taker, then status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
