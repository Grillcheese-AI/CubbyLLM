# 0095 - A B2 grammar and vocabulary test for the base and the talk seat, scored with no generation
status: done (Cowork, 2026-12-04: the read and the addendum's rows checked against the logs; the rows are in H-E24)
written: 2026-12-03 by Cowork · approved: 2026-12-03 by Nick ("yes") · hypothesis: H-E5 (the 450M base), H-E6 (the talk seat)

## Why
Nick asked what a textbook in the raw texts' language folder could give: *Destination B2: Grammar & Vocabulary with
Answer Key* (Mann and Taylore-Knowles, Macmillan). Cowork's read (2026-12-03): 28 units (14 grammar, 14 vocabulary),
14 reviews, 2 progress tests; 336 exercises with about 2,345 numbered items, every one keyed at the back. About 490
are four-option multiple choice, about 360 are "circle the correct word" (two or three options), about 100 are
gap-fills from a word box. The sections and the key parse line by line (a feasibility parse joined the items it
tried; the multiple-choice keys sit on one line an exercise, "1. B, 2. C, ...").

Today the seats' English is judged by reading samples. This gives a number per grammar area.

- **What it brings CubbyLLM:** a map of what the 450M knows of English, area by area (tenses, articles, conditionals,
  modals, the passive, reported speech, relative clauses; phrasal verbs, collocations, word patterns, word formation),
  and one score to read again after every adapter and every trunk change.
- **Over a conventional model:** fluency is usually judged by a reader or by another model; here it is scored against
  an answer key, with no model judging and nothing generated.
- **In plain words:** Cubby sits a B2 English exam, and we see which chapters it fails.

## Build
1. **The parser** (`validation/builders/`, the parsed test off-repo beside the source): section, exercise letter,
   task line, item number, the carrier sentence with its gap, the options, the key. Ligatures and spacing
   normalized. An item whose gap marker the conversion lost ("Ian a shower at the moment", Unit 1 E 1) is dropped,
   never guessed; report how many. Three scoreable kinds:
   - four options (A to D);
   - "circle the correct word" (the options written in the sentence, split at the slash);
   - a gap-fill whose exercise gives a word box (the box is the option set).
   Everything else (rewrites, matching, open gaps) is listed as not scored.
2. **The scorer** (`validation/`, reading the 450M through grilly2): for each option, the log-probability of the whole
   sentence with the option in the gap; the item is right when the keyed option scores highest. Primary: the summed
   log-probability of the full sentence. Secondary, reported beside it: the same per token. Say how the
   log-probability is read (grilly2's forward pass, or the logits hook under forced decoding).
3. **Arms:** `base450m_cont` alone; the base with the served talk adapter; and, if one local open model can be scored
   the same way (the LFM 2.6B), that as a reference row.
4. **The public twin:** BLiMP (CC BY 4.0, a small download: say its size before fetching), scored the same way, so a
   number can be published without the book's items.
5. **Was it trained on?** Before the read: look for the file (name and hash) in the manifests of the base's
   pretraining mixes and say what they show. The book prints its sentences with gaps and the answers apart, so a
   filled sentence is never in it; say so, and report the book's items and BLiMP side by side either way.
6. **Kept a test:** the exercises and the key are added to the corpus builders' exclusions, so no later trunk or
   adapter trains on them.

## Acceptance (pre-registered)
- The parser's counts: sections, exercises, items; scoreable items by kind; items dropped for a lost gap; a sample of
  30 parsed items checked by hand against the source (Cowork reads them).
- **The read, once:** accuracy by unit and by kind, with n and chance (25%, 50% or 33%, one in the box's size), and a
  bootstrap interval on the overall score, for each arm.
- **Flags (a measurement, not a pass):** an area is called weak below 60% on four-option items or below 75% on
  two-option items. The weak areas are listed for the next trunk or data order.
- **The regression line**, set from this read: an adapter's overall score may not fall below the base's by more than
  the interval's half-width.
- **Kill:** none; a parse that cannot be checked (the hand sample under 28 of 30 right) stops the order before the
  read.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where it touches served code: it does not; < 300 lines a file; `__wiring__`;
  tests pin the claim).
- The book is on the rights tracker as to buy: its items, the parsed test and the per-item results stay off-repo and
  out of every corpus; the repo gets counts and scores only. No local paths in committed files.
- Evaluation only: no item is ever a training row or a prompt example.
- The GPU is shared with the brain and the drafting server: run the read when neither is drafting.

## Out of scope
- The book's usage tables (word patterns, collocations, phrasal verbs, word families, irregular verbs, US and UK
  forms) as a check on Cubby's replies: a possibility noted by Cowork, to be re-derived from open sources if wanted.
- The explanations and the glossary as training text.
- French: a twin from an open French source, if this map proves useful.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `5d93429` (in progress), `4c3d069` (the parser and its items), `1c15989` (the scorer, its numbers,
  BLiMP's fetch, the held-out list, the trained-on search), `048d62a` (step 5's result; a closing quote kept), and
  this one (the read, the same-sample line, this Report).
- **Files:** `validation/builders/b2_book.py` (the book's exercises and key, line by line), `b2_items.py` (the three
  scoreable kinds; the other option's extent by rule), `build_b2_test.py` (the items and the hand sample beside the
  source, off-repo, in `_b2_test/`; the counts in the log), `fetch_blimp.py`, `held_out.py`;
  `validation/exp_0095_b2.py` (the read: arms base, talk, lfm), `exp_0095_stats.py` (its numbers; every arm also on
  lfm's ids when lfm scored a sample), `exp_0095_trained_on.py` (step 5).
- **Tests:** `tests/validation/test_b2_test.py` (5, on a made-up book: the join and a review's numbering, the items
  built and dropped, the extent rule and its refusals, a passage, the held-out list by name and by bytes);
  `tests/validation/test_exp_0095_b2.py` (3: a sentence's score and the strict-max rule with ties wrong, the report's
  flags, regression line and same-sample line, the token-run search across a chunk's end). The whole suite: 2,431 passed,
  51 skipped, 1 failed (`test_chat_driver_0079`: no `anthropic` module on this machine; not this order's).
- **The parser's counts** ([log](../../validation/logs/build_b2_test_2026-12-03.json); the book's SHA-256 there):
  44 sections (28 units, 14 reviews, 2 progress tests); 339 exercises (the key's 339); 3,063 numbered items and
  passage gaps, 2,365 joined to the key. **Scoreable: 806**: four options 514, circle the correct word 243 (one item a
  slash or a chain: 236 with 2 options, 6 with 3, 1 with 4), word box 49 (a box of 7 to 12). **Dropped: 81**, never
  guessed: the other option's extent unclear by rule 47 (a bare key against "auxiliary + verb form", a two-word
  phrase against one word: "is leaving / leaves", "would / used to"), both options keyed right 10, a gap the
  conversion lost 3 (the order's "Ian a shower" among them), several gaps 3, no options 2, the key not at the slash 4,
  slashes and key differ 2, the key not in the box 1, no key 5. **Not scored** (rewrites, matching, open gaps, a box
  word's form to change, error hunts): by task, in the log. Against Cowork's estimate (about 490 / 360 / 100): the
  four-option count is met; "circle" is lower because 63 circle exercises are error hunts (the extra or the incorrect
  word); "box" is lower because 16 of the 24 box exercises ask for a box word's form changed, and the order scores
  the box as the set.
- **The hand sample:** 30 items (seeded), `_b2_test/hand_sample.md`. Read by me first, four faults fixed before it
  went to Cowork (a passage title joined in, a box word not capitalized at a sentence's start, "no word" taken
  literally, no split after a closing quote; a fifth, a dropped option taking the sentence's `,'` with it). **Cowork's
  count: 30 of 30** (each sentence found in the book, each key looked up on its own): the kill line (under 28) is not
  hit.
- **Task lines with stray words** (Cowork's note 2): 6 of the 339 exercises' task lines took words from the page
  (a word list printed beside the task, or a passage's first words): Units 4 B, 8 B, 14 B and 18 B (circle), 7 H
  (four options), 26 H (not scored). None is a box exercise, and none can become one: a line joins the task only
  while the exercise has no box and no body yet, and the box is read from its own "•" lines. The items' sentences
  come from the items, so the stray words reach no scored sentence. (A count by eye of the task lines that do not
  end as a sentence: 27; the other 21 are the instruction itself wrapping onto its second line.)
- **Step 5, trained on?** The manifests: the book entered the corpus pipeline (manifest key 5998, moved to the
  books' language domain), and both its copies were quarantined on 2026-07-30 as failed extractions, before the
  re-tokenization the pinned cache comes from; a third copy in kbtxt was dropped as a duplicate. The tokens: 20 runs
  of 12 tokens from the book, searched exactly in the pinned cache's books and kbtxt shards: **0 of 20 in both**; a
  control book of the same folder: 19 of 20 in books ([log](../../validation/logs/exp_0095_trained_on_2026-12-03.json)).
  The 450M's base caches are subsets of these shards. And the book prints its sentences with gaps and the answers
  apart, so a filled sentence was never in it either way.
- **Step 6, kept a test:** `validation/builders/held_out.py` lists the book by name ("Destination B2", "_b2_test")
  and by its two copies' SHA-256; `--sources` scans a corpus's globs: the pretraining sources' 55 globs hold neither
  copy. The pipeline outside the repo excludes by keeping files out of its globs, and the book's copies are out.
- **BLiMP:** 67 files, 4.0 MB, 67,000 pairs (CC BY 4.0), fetched into the datasets folder (`_files.json` keeps the
  hashes).
- **Measured, the read once** ([log](../../validation/logs/exp_0095_b2_2026-12-04.json); summed log-probability of
  each option's sentence, the keyed one right only if strictly above every other; per-token score beside it). Base
  and talk on grilly2 (the card, alone: the book 33 s and 37 s, BLiMP about 1,100 s an arm in 7 parts); lfm
  (LiquidAI's LFM2.5-2.6B base, the reference row) on the CPU, 6 threads.

  | | the book: all (n 806, chance 31.6%) | four (514, 25%) | circle (243, 49.5%) | box (49, 11.3%) | BLiMP (67,000 pairs, 50%) | BLiMP, lfm's 1,340 |
  |---|---|---|---|---|---|---|
  | base | **87.1%** [84.7, 89.3] | 87.2% | 88.9% | 77.6% | **80.3%** [80.0, 80.6] | 80.4% [78.3, 82.4] |
  | talk | **86.6%** [84.2, 88.8] | 87.7% | 87.7% | 69.4% | **80.3%** [80.0, 80.6] | 79.7% [77.5, 81.7] |
  | lfm | **84.6%** [82.1, 87.1] | 83.7% | 89.3% | 71.4% | — | 74.4% [72.0, 76.8] |

  - **The regression line:** the book, base 87.1% with a half-width of 2.3 points: an adapter's floor is **84.8%**;
    talk's 86.6% holds. BLiMP: base 80.28%, half-width 0.29: floor **79.98%**; talk's 80.28% holds.
  - **lfm on BLiMP is a sample:** all of BLiMP on the CPU would take about 31 h, so lfm scored 20 pairs a phenomenon
    (seeded, 1,340 pairs, 2,359 s); the last column reads every arm on those ids. Its score below the 450M's is the
    measurement, not a scoring fault: on 40 pairs of its two weakest phenomena, one sentence at a time and in batches
    of 16 give the same scores (within 0.0002) and the same 12 right.
  - **By BLiMP field (base / talk):** morphology 91.7 / 92.0%, syntax 76.4 / 75.8%, semantics 75.4 / 75.9%,
    syntax_semantics 74.6 / 75.2%. The lowest phenomena, both arms, are below chance: principle_A_reconstruction
    (base 23.4%, talk 35.5%), sentential_subject_island (24.6 / 27.9%), wh_vs_that_with_gap_long_distance
    (34.4 / 40.5%), existential_there_quantifiers_2 (36.1 / 50.8%).
  - **The box kind** (Cowork's note 1) is reported apart and kept out of the weak-area flags: the book's rule is one
    word a gap over the whole exercise, so another box word can be English in a single gap ("What / Which
    responsibility is it..."), and a sentence scored alone cannot see the rule. Its score is a floor.
  - **Weak areas (a measurement, not a pass):** base: modals on two options (n 1, 0%), conditionals on two options
    (n 4, 25%), future time on two options (n 4, 50%), questions on two options (n 9, 67%), Vocabulary: Food and
    drink (n 10, 70%), Vocabulary: Work and business (n 7, 71%). Talk adds past time on four options (n 8, 50%) and
    drops Work and business. Every flag rests on 1 to 10 items: listed for the next trunk or data order, not a
    finding on its own. **The key is British usage** (Cowork's note 3: "make of car", "practise"): a distractor can
    be good English elsewhere ("brand of car"), which weighs on the two vocabulary flags.
- **Not verified here:** lfm's BLiMP beyond the sample; whether the per-token score (beside each number) or the sum
  is the better primary for the box kind.
- **Found on the way:** the base and the talk seat score the same on BLiMP to the pair count's last digit
  (53,787 of 67,000 each), yet they disagree on 5,408 pairs; on the book talk loses 8 points on the box kind (n 49) and gains half a
  point on four options.
- **Questions:** none.

## Review (Cowork, 2026-12-04): the read stands
- **Checked against the log** (`exp_0095_b2_2026-12-04.json`): the book, base 87.1% [84.7, 89.3], talk 86.6%, lfm
  84.6%; BLiMP, base and talk 80.28% [80.0, 80.6] on all 67,000 pairs; on lfm's 1,340 pairs, base 80.4%, talk
  79.7%, lfm 74.4%. The floors: 84.8% on the book, 79.98% on BLiMP.
- **The three notes of the hand sample are answered** (the box kind apart, the six task lines, the key's British
  usage). The weak areas rest on 1 to 10 items each: a list for the next data order, not findings.
- **For 0079:** the learning curve's adapters are read against the two floors when they come home: the book on each
  (under a minute), BLiMP on arm A (about 19 minutes on the card).
- The order closes with the addendum's rows.

## Addendum: reference rows at equal tokens, Pythia-410M and SmolLM2-360M (Nick, 2026-12-04: "yes"; Code A)
**Why.** Nick: "so we beat all other small model like pythia on token efficiency". Not shown yet. The base has read
7.57B tokens (2.77B, then 4.80B: H-E5's two runs) and scores 80.28% on BLiMP. Pythia's models read 299.9B tokens and
SmolLM2-360M 4T (their model cards), and neither has been scored with this scorer. Pythia keeps a checkpoint every
1,000 steps of 2,097,152 tokens, so it can be read after as much text as the base has seen.
- **What it brings:** a claim about how little text Cubby needs that rests on one test, one scorer and the same
  number of tokens read.
- **Over a conventional model:** small open models are trained on 40 to 500 times more text; this says what that
  text buys on grammar and usage, and what it does not.
- **In plain words:** Pythia sits the same exam after as much reading as Cubby, and again after 40 times more.

**The rows.** Nick approved these three downloads and no other. Each comes from its project's own Hugging Face
repository; its size, licence and revision go in the inbox before the fetch.
1. `EleutherAI/pythia-410m` at step 4,000 (8.39B tokens read, the first checkpoint above the base's 7.57B; the
   revision's name as the repository gives it). Apache 2.0.
2. `EleutherAI/pythia-410m` at step 143,000, its last (299.9B tokens).
3. `HuggingFaceTB/SmolLM2-360M`, the base model, not Instruct (4T tokens). Apache 2.0.

**The scorer is this order's own, unchanged:** the summed log-probability of each sentence, the model's start
token first as lfm's arm has it; the keyed or acceptable sentence is right only if strictly above every other; the
per-token score beside it. One new arm reads any Hugging Face causal model by repository and revision (lfm's path,
made general), on the CPU with torch.

**What is read.** The book: all 806 items. BLiMP: all 67,000 pairs if a model takes under 6 hours on the CPU (timed
on its first 2,000 sentences); else 200 pairs a phenomenon (13,400, seeded as lfm's sample was), with base and talk
read on the same ids from their stored rows.

**Reported for each row:** the repository, the revision, the files' hashes; total parameters (the base's 576M
beside them); tokens read; both scores with their intervals; BLiMP by field.

**What may be said (pre-registered; BLiMP overall and the book, each with its interval; "level" is overlapping
intervals):**
- **Against Pythia at step 4,000:** the base above or level: "after the same amount of text, Cubby's grammar is at
  least Pythia-410M's". The base below: Cubby is not more token-efficient than Pythia on this test, and the Report
  says so as plainly.
- **Against Pythia's last step and SmolLM2:** the base level or above: "the same score on 40 (530) times less
  text". Below: the gap, in points, is what the extra text buys here.
- **Not claimed from these rows:** anything beyond grammar and usage (knowledge, reasoning, chat).

**Printed with the table, always:** BLiMP is learned from little text (the BabyLM models, trained on 100M words,
report about 85%; they are masked models scored another way); the models' parameters differ; a summed
log-probability is compared inside one model only, never across models.

**Constraints.** Evaluation only. The models stay in the Hugging Face cache, off the repo; nothing is trained on
them or on what they write. The card is not used. The CPU is shared with 0099's timings: a read runs while Code B is
not timing, and both inboxes say when it starts and ends.

### Report, the addendum (Code A, 2026-12-04)
**Commits:** `a737d27` (the `hf` arm of `validation/exp_0095_b2.py`; `validation/exp_0095_reference.py`, the table and
the verdicts; `tests/validation/test_exp_0095_hf.py`, 2 tests), this one (the table's log). Log:
`validation/logs/exp_0095_reference_2026-12-04.json`. BLiMP's per-pair rows stay untracked in `validation/logs/`
(`_exp_0095_blimp_<label>.rows.jsonl`), the book's beside its items, off the repo.

**What was read:** all 806 items of the book and all 67,000 BLiMP pairs for each model. Timed first on 2,000 sentences
(Pythia step 4,000: 46 s, so 0.8 h for BLiMP, under the 6 h line); measured: 54, 54 and 58 min for BLiMP, about 2 min
for the book. CPU only, 6 threads, torch fp32, the models from the local cache by commit (`HF_HUB_OFFLINE=1`); the
inboxes said when each read started and ended. The card was not used.

**The rows:**

| row | repository @ revision (commit) | model.safetensors SHA-256 | parameters | tokens read | x the base |
|---|---|---|---|---|---|
| base (`base450m_cont`) | ours | (0095's read) | 576M | 7.57B | 1 |
| Pythia, step 4,000 | `EleutherAI/pythia-410m` @ `step4000` (`bbae7110cd5c6718b1e655c87a455527760a4f6b`) | `3b9d93d63fa30abb83503c33e02ff9671202f4da358a5ed47aa123b3427de91d` | 405.3M | 8.39B | 1.1 |
| Pythia, step 143,000 | `EleutherAI/pythia-410m` @ `step143000` (`bba6a464f54bbf08fc174cfb351d9794d58af21d`) | `1c88b0bf18293fae0e09c1d978b14b1adb08cb6a83154463133982fe460fcea4` | 405.3M | 299.9B | 39.6 |
| SmolLM2-360M (base) | `HuggingFaceTB/SmolLM2-360M` @ `f8027fd0eaeea54caa13c31d31b9fdc459c38b49` | `7aaff6661428bed033abba9522bec81938678642cca3181fe752b6ca9e1e540f` | 361.8M | 4T | 528 |

**Scores** (primary: the summed log-probability; 95% bootstrap interval; per token beside it):

| row | the book (806) | per token | BLiMP (67,000) | per token |
|---|---|---|---|---|
| base | **87.10%** [84.74, 89.33] | 85.11% | **80.28%** [79.99, 80.58] | 78.64% |
| talk (talk_v3a) | 86.60% [84.24, 88.83] | 85.73% | 80.28% [79.99, 80.57] | 78.95% |
| Pythia, step 4,000 | 84.00% [81.51, 86.35] | 81.89% | 79.10% [78.79, 79.41] | 76.96% |
| Pythia, step 143,000 | 91.44% [89.45, 93.42] | 89.95% | 81.85% [81.56, 82.13] | 79.57% |
| SmolLM2-360M | 92.56% [90.69, 94.29] | 90.57% | 81.40% [81.11, 81.70] | 78.92% |

**BLiMP by field** (BLiMP's own field labels, both spellings kept; pairs in brackets):

| field | base | talk | Pythia 4,000 | Pythia 143,000 | SmolLM2 |
|---|---|---|---|---|---|
| morphology (18,000) | 91.7 | 92.0 | 91.6 | 93.3 | 93.3 |
| syntax (26,000) | 76.4 | 75.8 | 75.4 | 77.9 | 76.6 |
| semantics (9,000) | 75.4 | 75.9 | 70.7 | 73.7 | 74.2 |
| syntax_semantics (13,000) | 74.6 | 75.2 | 73.7 | 78.5 | 78.3 |
| syntax/semantics (1,000) | 93.5 | 91.7 | 95.3 | 95.8 | 96.7 |

**The verdicts, as pre-registered** ("level" is overlapping intervals):
- **Pythia at step 4,000** (1.1 times the base's text): the book **level** (87.1 [84.7, 89.3] against 84.0 [81.5,
  86.4]), BLiMP **above** (80.28 [79.99, 80.58] against 79.10 [78.79, 79.41]). So: **"after the same amount of text,
  Cubby's grammar is at least Pythia-410M's."** The book's 3.1 points do not separate on 806 items; BLiMP's 1.2 do.
- **Pythia at step 143,000** (40 times the text): **below** on both. The gap is what the extra text buys here: 4.3
  points on the book, 1.6 on BLiMP.
- **SmolLM2-360M** (528 times the text): **below** on both: 5.5 points on the book, 1.1 on BLiMP.
- **Not claimed from these rows:** anything beyond grammar and usage (knowledge, reasoning, chat).

**Printed with the table, always:**
- BLiMP is learned from little text: the BabyLM models, trained on 100M words, report about 85% (masked models,
  scored another way).
- The models' parameters differ: the base's 576M against 405M and 362M.
- A summed log-probability is compared inside one model only, never across models.

**Seen, not claimed:**
- On BLiMP the base beats the early Pythia most on semantics (+4.7 points); morphology is level for all at 91.6 to 93.3.
  The later models gain most on syntax_semantics (+3.7 to +3.9 over the base).
- Per token, BLiMP's gaps shrink: base 78.64%, SmolLM2 78.92%, Pythia's last step 79.57% (under 1 point). The
  primary score is the sum, as registered; the per-token one is beside it, not a verdict (no interval computed).

**What I could not verify:** the tokens read are the model cards' figures, not measured (Pythia's step 4,000 is 4,000
steps of 2,097,152 tokens; step 143,000 is the card's 299.9B; SmolLM2's 4T). The base's 576M is the order's figure
for the 450M's total parameters.

## Review of the addendum (Cowork, 2026-12-04): the rows stand, and the order closes
- **Counted again from the rows.** BLiMP, the same 67,000 pairs in every file: base 53,787 right (80.28%), talk
  53,787, Pythia step 4,000 53,000 (79.10%), step 143,000 54,842 (81.85%), SmolLM2-360M 54,536 (81.40%). The book,
  of 806: 702, 698, 677, 737 and 746. The table, the fields and the intervals match the log
  (`exp_0095_reference_2026-12-04.json`).
- **The verdicts follow the registered rule.** Against Pythia at step 4,000 the book is level and BLiMP is above, so
  the sentence may be said: "after the same amount of text, Cubby's grammar is at least Pythia-410M's". Against
  Pythia's last step and SmolLM2 the base is below on both. The book's "below" against Pythia's last step rests on
  intervals 0.1 point apart (89.33 and 89.45).
- **What the sentence covers:** one reference model at one step, English grammar and usage, 576M parameters against
  405M. It is not "more token-efficient than every small model": the curve over nine Pythia steps, two more models,
  French and bits a byte are 0100's.
- **Seen, not claimed** (pair by pair on BLiMP): the base alone is right on 5,956 pairs and Pythia at step 4,000
  alone on 5,169; against its last step 4,504 and 5,559; against SmolLM2 4,812 and 5,561.
- **Recorded:** H-E24 in `docs/hypotheses/07_E_hardware_economics_and_the_seats.md` carries the rows.
