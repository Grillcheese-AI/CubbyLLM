# 0100 — How little text the backbone needs: public tests in two languages, against a standard model at equal tokens
status: in progress (Code A, 2026-12-04; the fetches on Nick's "all good"; step 0 read 2026-12-05; paused 2026-12-12 on Nick's "yes": 0101 goes first, then steps 1 to 4 resume; every home row read 2026-12-14; CroissantLLM and LFM2.5 wait for Nick's Colab run, `notebooks/eval_0100.ipynb`)
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: 2026-12-04 by Nick ("yes and all 5") · hypothesis: H-E24

## Why
Nick, 2026-12-04: "so we beat all other small model like pythia on token efficiency", then a benchmark plan (four
pillars, four or five baselines, four fairness rules). What is measured today does not carry the claim:
- **The base** (576M parameters) read 7.57B tokens in two runs (2.77B, then 4.80B: H-E5) and scores 80.28% on BLiMP
  and 87.1% on the B2 book (0095).
- **The models it would be compared with** read far more (Pythia-410M 299.9B tokens, SmolLM2-360M 4T, CroissantLLM
  3T, their cards and papers), and only the LFM2.5-2.6B has been scored with our scorer, on a sample.
- **Grammar by scoring is learned from little text:** the BabyLM models, trained on 100M words, report about 85% on
  BLiMP, and a 125M model trained on 92.47M French words reports 85.97% on QFrBLiMP (arXiv 2609.17435). A score
  alone, set beside a token count, proves nothing.
- **What can carry it:** Pythia keeps a checkpoint every 2.1B tokens. A standard transformer of about the base's size
  can be read after exactly as much text, on the same tests, by the same scorer.

- **What it brings:** a claim an outside reader can check: how much text the backbone needed, on public tests,
  against a standard model at the same tokens and against models that read 40 times more and upward.
- **Over a conventional model:** small open models spend hundreds of billions to trillions of tokens because their
  knowledge has to be in the weights. SERA keeps it outside, so the backbone only has to learn the language. This
  order measures whether that holds.
- **In plain words:** the same public exams for Cubby and for other small models, with how much each had to read
  printed beside every score.

## H-E24 (pre-registered)
After the same number of tokens read, Cubby's base is at least level with a standard transformer of its size
(Pythia-410M's checkpoints) on English grammar by scoring and on bits a byte of new text. The gate and the kill are
in Acceptance. Not claimed: knowledge or reasoning in the weights.

## Build
Evaluation only; 0095's scorer and the arm its addendum adds (a Hugging Face causal model by repository and
revision). 0095's addendum is this order's first slice and is not repeated.
0. **The French share, first.** A language pass over a seeded sample of the token blocks the two runs read, by
   source: the tokens in English, in French, in anything else. No French number is read before this is reported.
1. **The models** (each a download that needs Nick's yes by name; its size, licence and revision in the inbox before
   the fetch; from its project's own repository; kept off the repo):
   - the base, `base450m_cont`, no adapter;
   - **the reference curve:** `EleutherAI/pythia-410m` at steps 1,000, 2,000, 3,000, 4,000, 8,000, 16,000, 32,000,
     64,000 and 143,000 (2.10B to 299.9B tokens; steps 4,000 and 143,000 are 0095's addendum);
   - **read at far more text:** `HuggingFaceTB/SmolLM2-360M` (0095's addendum), Qwen2.5-0.5B's base model,
     CroissantLLM's base (1.3B, English and French 1:1), and the LFM2.5-2.6B base already here. A repository's
     exact name is checked on its card before the fetch.
2. **The sets, public first:**
   - **English grammar:** BLiMP, all 67,000 pairs, the raw summed log-probability (the published way; a pair is
     compared inside one model, so tokenizers do not enter).
   - **French grammar:** QFrBLiMP (1,761 pairs, 20 phenomena, each judged by 12 Quebec-French speakers; arXiv
     2509.25664), scored the same way. MultiBLiMP's French pairs beside it if their licence allows (subject-verb
     agreement only). No translated BLiMP.
   - **Bits a byte on new text, both languages:** 500 Wikipedia articles a language first created in the 30 days
     before the read, cut at paragraph ends into pieces of at most 2,000 bytes; each piece scored alone from the
     model's start token; the total of -log2 p over the total bytes. The repo keeps titles and revision ids; the
     text stays off it.
   - **A generation check, both languages:** the first 200 bytes of 100 of those articles as prompts, 128 new tokens,
     greedy and sampled. Counted: a loop (a 4-gram three times), the share of distinct word pairs, the reply's
     language. Reported.
   - **One reading number a language:** XNLI's test set in English and in French, three-way, by scoring (the
     lm-evaluation-harness template). Reported with chance (33.3%); never part of the claim.
   - **The private twin:** the B2 book's 806 items, beside the public rows.
   - **Many-option items** (the book) also by the log-probability over the option's bytes, in place of the per-token
     score: it does not depend on a tokenizer.
3. **The contamination scan:** every public set against the token blocks the two runs read, all of them, in one
   pass: whole sentences (after normalising) and runs of 13 tokens. The overlap rate of each set is reported. The
   other models' corpora cannot be scanned, and the table says so.
4. **The table and the plot.** A row a model: total parameters, tokens read with its source (French tokens where
   known), each score with its interval. One plot a measure: the score against the log of the tokens read, Pythia's
   nine checkpoints joined as a line, every other model a point. No "score per billion tokens": a ratio rewards
   whichever model read least.
5. **The system's rows** are not built here: GSM8K with and without the VM, right, wrong and refused, comes from
   0078's read when it closes, and its French items after.

## Acceptance (pre-registered)
- **The scorer is checked first:** Pythia-410M's last step on BLiMP within 0.5 points of the number in Pythia's own
  `evals/` folder (lm-evaluation-harness). Outside it, the reason is found before any row is read.
- **Step 0** is reported with its interval before any French number.
- **Every model on the full sets,** with bootstrap intervals; "level" is overlapping intervals.
- **H-E24, English, at equal tokens:**
  - **Gate:** the base at least level with Pythia-410M at step 4,000 (8.39B tokens, more than the base read) on
    BLiMP and on bits a byte.
  - **Kill:** the base below Pythia-410M at step 3,000 (6.29B tokens, less than the base read) on both, the
    intervals apart. Then there is no token-efficiency claim for the backbone, the Report says so as plainly, and
    what the papers claim rests on the system alone.
  - **Between the two:** mixed, said measure by measure.
  - **The factor:** for each measure, the first Pythia checkpoint whose score is at least the base's; its tokens
    over 7.57B is the factor against a standard transformer (under 1 if Pythia gets there on less text).
- **Against the models that read far more:** the gap in points and in bits a byte, with "times more text" beside
  it. Level: "the same score on N times less text". Below: the gap is what the text buys. No gate.
- **French:** reported. No model can be read at equal tokens in French, and the 85.97% of the 92.47M-word model
  (arXiv 2609.17435) is printed beside the rows, not run again.
- **Contamination:** each set's overlap rate; a set above 0.1% of its items is marked in the table.
- **Printed with the table, always:** the base is one training run, so there is no run-to-run spread; the models'
  parameters differ; the other corpora were not scanned.

## Constraints
- **Downloads:** only the models and sets Nick names. Sizes, licences and revisions are written before each fetch. A
  licence that allows evaluation only (XNLI's) is respected as such; nothing here trains anything.
  **Approved by Nick on 2026-12-04 ("all 5"), and nothing beyond them:** (1) Pythia-410M at steps 1,000, 2,000,
  3,000, 8,000, 16,000, 32,000 and 64,000; (2) Qwen2.5-0.5B's base model; (3) CroissantLLM's base model; (4)
  QFrBLiMP, and MultiBLiMP's French pairs if their licence allows; (5) XNLI's English and French test sets. The
  Wikipedia articles of the bits-a-byte set are fetched from Wikipedia itself, their titles and revision ids kept.
- **Every number traces to a log** in `validation/logs/`; nothing is rounded beyond its log; a published number is
  printed with its source and checked against it.
- **The machine is shared:** the card and the CPU are Code B's while it is timing 0099. A baseline that would take
  more than 6 hours on the CPU may run on Colab (Nick's run): say so first.
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim; no local paths in committed
  files). The sets' text and the models stay off the repo.

## Out of scope
- BoolQ, FQuAD and PIAF: reading by a base model alone is not what SERA claims, and the reader's own test is 0077's.
- A French textbook as the book's twin: it needs a book and its rights; Nick names one if he wants it.
- Chat rows (an adapter against an instruct model): after 0079 has an adapter that passes its gate.
- Training anything, and any change to the base.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
