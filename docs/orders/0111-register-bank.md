# 0111 — A register bank that teaches itself tone: competitive Hebbian assemblies over word and sentence codes, against plain controls
status: review (Cowork, 2026-12-09: the read hits the kill line; H-S14 falsified as designed; the code pushed on `cowork/0111` and merged into master, `816ad46`, Nick: "yes")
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
<!-- Cowork, 2026-12-09 -->
**In one line:** the learning rule makes the bank worse than the same bank not learning, on every input, and it
forgets what it learned first (32.5, 29.5 and 67.0 points): the kill line. H-S14 is falsified as designed.

- **Commits:** `52b61f5` on `cowork/0111` (from master `e9eab59`), pushed and merged into master (`816ad46`) on Nick's yes.
- **Files:**
  - `cubbyllm/snn/register_bank.py`: the reference, numpy (the bank, its spiking form, online k-means, the fixed form).
  - `cubbyllm/ops/grilly_register.py` (Nick: "snn shouldn't be cpu based ... we should use grilly2 modules and
    shaders", "grilly2 should be torch 1:1"): the same arithmetic in torch's API only, on grilly2 (`import grilly`)
    or torch (`lib=torch`); grilly2's fused LIF step for the spiking form.
  - `validation/exp_0111_register.py`, `validation/register_data_0111.py`: the read (numbers only).
  - `tests/snn/test_register_bank_0111.py`, `tests/ops/test_grilly_register_0111.py`.
  - Logs: `exp_0111_register_2026-12-09_grilly_we.json` (inputs W and E), `_grilly_wi.json` (W keeping its IDF weight).
- **Tests:** 23 pass with `python3` (grilly2 and torch), the 0097 SNN tests and the guards included: the card matches
  the reference while learning (1e-4), the spiking form differs on at most 0.2% of the spike counts, and the same file
  run on torch gives what grilly2 gives. With `.venv-dml` (grilly v1) the card test skips.
- **Measured** (the card, an RX 6750 XT; 9 registers x 100 stream / 50 fit / 50 test documents of 200 tokens or 10
  lines; tone: Ekman's 7 groups x 150 fit / 100 test single-label comments; chance 11% and 14%):

  | input | arm | registers | tone | first four, old readout after the rest (drop) |
  |---|---|---|---|---|
  | W (word codes, unit-normed) | raw | 0.7844 | 0.3671 | - |
  | | bank_fixed | 0.7267 | 0.3171 | - |
  | | bank | 0.5711 | 0.2071 | 0.89 -> 0.565 (0.325) |
  | | spiking | 0.6200 | 0.2000 | 0.92 -> 0.365 (0.555) |
  | | kmeans | 0.5444 | 0.2157 | 0.795 -> 0.695 (0.100) |
  | E (the ear's sentence codes) | raw | 0.7600 | 0.3343 | - |
  | | bank_fixed | 0.6644 | 0.2114 | - |
  | | bank | 0.4956 | 0.1786 | 0.80 -> 0.505 (0.295) |
  | | spiking | 0.4933 | 0.1814 | 0.735 -> 0.38 (0.355) |
  | | kmeans | 0.5156 | 0.1643 | 0.665 -> 0.46 (0.205) |
  | Wi (W with its IDF weight) | raw | 0.8089 | 0.4886 | - |
  | | bank_fixed | 0.7844 | 0.3757 | - |
  | | bank | 0.5644 | 0.2114 | 0.92 -> 0.25 (0.670) |
  | | spiking | 0.5378 | 0.1543 | 0.92 -> 0.25 (0.670) |
  | | kmeans | 0.6889 | 0.2729 | 0.94 -> 0.615 (0.325) |

  - **Learning matters:** no. `bank` is 15.6 (W), 16.9 (E) and 22.0 (Wi) points under `bank_fixed`.
  - **Nothing lost:** no. `bank` is 21.3, 26.4 and 24.5 points under `raw`.
  - **It keeps what it learned:** no; **kill:** yes (drops of 32.5, 29.5 and 67.0 points; the line is 20).
  - **Healthy units:** yes (every unit wins; the top unit 3.3%, 4.5%, 3.5% of the steps).
  - **The spikes' line:** held on W (+4.9) and E (-0.2), not on Wi (-2.7).
  - **Cost:** the card learns a stream of 121,759 words in 16.6 s (the CPU took 38.8 s for a fifth of it).
- **Found on the way:**
  - **What survives:** the bank not learning (a sparse random projection with k winners) keeps 93% (W) and 97% (Wi)
    of the raw codes' register accuracy in 1,024 numbers instead of 10,240. The registers are in the codes; the
    learning rule is what loses them.
  - **A slower rule does not save it** (exploratory, not a line): at a learning rate of 0.002, W's `bank` reads
    0.5267 (lower than at 0.02).
  - **The design's homeostasis rate (0.05) is too slow:** on a stream with one strong shared direction, 0.2 left 66% of
    64 units silent and one unit winning 31% of the steps; the module uses 1.0.
  - **Unit-norming each word drops the served encoder's IDF weight** (0097's W does this too); keeping it (Wi) helps
    the raw codes and the fixed bank, not the learning one.
  - **The spiking form saturates:** at T = 4 most winners fire on every step, so it picks the bank's winners (ties go
    by drive) and learns with binary activity.
  - **Tone from a bag of codes is weak** (raw at best 0.4886 over 7 groups): a labelled readout (as the `ear`
    learns valence) is the route for tone, not unsupervised assemblies.
  - **grilly2 has no `Tensor.std`** (torch has): the card code writes it out; a gap for torch 1:1.
  - **The machine's `python3`** (the Store Python 3.12) now imports grilly2 (a `.pth` to grilly2's `python/`, as
    grilly2's own venv does; building from source needs the LunarG Vulkan SDK); grilly v1 was uninstalled from it
    (Nick: "install it"); cubemind and elephant still import there.
- **Questions:** whether to push `cowork/0111` (the card bank and the tests stand on their own), and whether tone goes
  on as a labelled readout over the raw codes (a small order) or stops here.
