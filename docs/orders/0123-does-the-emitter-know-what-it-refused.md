# 0123 — Does the emitter know what kind of question it refused? A probe of the programs seat's state
status: review (Cowork, 2026-12-10 ET: the line is met, not void; the word codes come close behind; merging waits for Nick); taker: Cowork, on `cowork/0123`
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes", after CubbyConsul's board reviewed 0122; he
offered a T4, and the local card was measured as enough) · hypothesis: H-A18 (new, `docs/hypotheses/03_A_memory_and_forgetting.md`); after H-A17 (falsified)

## Why
0122 grouped Cubby's refused turns by the served word table's codes and found none of the three planted question
types (comparative, superlative, count; `validation/logs/exp_0122_2026-12-10.json`): the codes weight names and topic
words, so the groups followed topic. Before another grouping, CubbyConsul's board (session
`2026-12-10-what-should-cubbyllm-do-next-to-turn-wha`, $1.37) put the cheaper question first: does the emitter's own
state already carry a question's form? If it does, refusals can be grouped by what they ask instead of what they are
about; if it does not, grouping on the emitter is pointless and gaps have to be found from the VM's side. The board's
skeptics named the confound a naive probe would pass by (planted Mintaka against other benchmarks tells sources apart,
not forms), so the probe is read inside one source, across topics it never trained on.
- **What it brings:** a measured answer, in about half an hour of the card, to whether Cubby's emitter can sort its
  own failures by kind.
- **Over a conventional model:** an LLM's failures are found by people reading transcripts or by another model
  labelling them; here the question is whether the model's own state names the kind of question it could not answer,
  checked against labels made by the benchmark's authors.
- **In plain words:** before trying another way to sort what Cubby can't answer, we check whether Cubby itself already
  "knows" what kind of question it failed.

## Build
1. **Questions:** Mintaka's train split in English (14,000; nine types by its authors' `complexityType`: generic 2,800,
   and 1,400 each of comparative, superlative, count, ordinal, intersection, difference, multihop, yesno; eight
   categories of 1,750). Labels are the authors', never a rule's or a model's. Mintaka's dev and test are not read.
2. **The state:** the programs seat (the 450M base export `base450m_cont`, the emitter adapter
   `cubby450m_v12e_w_step_cont` that 0054 froze and 0122 ran) on grilly2, `Cubby450mTrunk.hidden("programs", ids)`
   over the emitter's prompt frame (`emit/format.py`: `PROMPT_HEAD + question + PROMPT_TAIL`). The question is not
   annotated by the host (that needs the served store, and a refusal before the emitter has none). Two poolings
   are kept, the mean over the question's tokens and the prompt's last token. Turns go one at a time, in short
   runs with resumable chunks, as 0097's `--states` did. States are kept off the repo.
3. **The split:** two of the eight categories, drawn by seed 123, are the gate (3,500 questions), read once. The
   other six are dev, read by leave-one-category-out, where the pooling (mean or last) and the regularisation
   (C in 0.01, 0.1, 1, 10) are chosen by the mean AUROC of the three types.
4. **The probe:** for each of comparative, superlative and count, a logistic regression, one type against all eight
   others (ordinal and yesno included, the hardest negatives), on standardised states, fit on the six dev categories,
   read on the gate's two.
5. **Baselines, same split and probe:** (a) the served word table's codes (0122's representation, `FastWordEncoder`);
   (b) the labels shuffled within each category (the leak check).
6. **Transfer, reported only:** the count probe at its gate threshold (10% false positives among the gate's other
   types), run on 0054's 10,492 refused turns. Two shares are reported: the share of the turns that say "how many"
   or "number of" that it flags, and the share of the flagged turns that say one of them. These words are a rough
   rule and counts only, so no label of the background is claimed.
7. `validation/exp_0123_state_probe.py` (STANDALONE): `--states` (the card, resumable), then `--read` (CPU). Its log
   is `validation/logs/exp_0123_<date>.json` (numbers only); the questions and states stay off the repo.

## Acceptance (pre-registered; written before any state is read)
- **Line:** on the gate, the programs seat's state gives comparative, superlative and count each a one-against-rest
  AUROC of at least 0.85.
- **Kill:** any of the three under 0.85.
- **Void:** the shuffled-label probe over 0.60 on any type; then the read is not used, and the Report says why.
- **What each outcome decides** (each next step is its own order, on Nick's word):
  - Line met: regroup refusals on the programs seat's state, with 0122's grouper, line and planted types, and the
    word codes as the baseline.
  - Kill: grouping refusals is dropped. The next key for 0049 comes from the VM's side: the refusal's own trace,
    or program shapes (count, compare, most) tried on refused turns.
- **Reported:**
  - per type, the AUROC and the recall at 10% false positives, for the state and for both baselines;
  - the chosen pooling and C;
  - the transfer shares;
  - the state's time a question on the card;
  - the card time in all.

## Constraints
- Rules in `CLAUDE.md` hold. The probe reads, nothing trains the seat, nothing served changes.
- The card is shared: short runs, and a note in both inboxes before and after.
- No download. Mintaka and 0054's records are already on this machine. Question text and states stay off the repo.

## Out of scope
- Grouping on the state (the next order if the line is met), the VM-side gap finder (the next order if killed), the
  ledger's refusal-code field (the board's step 4), and 0049's T1 night.

## Report
- **Commits:** `de164ad` (the script and tests, before any state was read) and this one, on `cowork/0123` (local,
  not pushed).
- **Files:**
  - `validation/exp_0123_state_probe.py` (STANDALONE);
  - `tests/test_exp_0123_state_probe.py`;
  - the logs `validation/logs/exp_0123_states_2026-12-10.json` and `exp_0123_read_2026-12-10.json` (numbers only);
  - the states, off the repo: `<data>/probe_0123/`, 49 chunks.
- **Tests:** 5 new, all pass:
  - the AUROC against a brute count, ties included;
  - the recall at a false-positive rate;
  - the gate's two categories drawn by seed;
  - the leak check's shuffle keeping each category's mix of types.
- **Measured** (the card for the states, the CPU at 6 threads for the read):
  - **The split:** the gate is books and politics (3,500 questions, 350 of each type); dev is the other six
    categories (10,500).
  - **Dev** (leave one category out, the mean AUROC of the three types):
    - the state with mean pooling: 0.9876 at C 0.01, chosen;
    - the state at the prompt's last token: 0.9866;
    - the word codes: 0.9766, at C 0.01.
  - **Gate, the programs seat's state** (AUROC, and the recall at 10% false positives):

    | Type | AUROC | Recall at 10% false positives |
    |---|---|---|
    | comparative | 0.994 | 0.9857 |
    | superlative | 0.989 | 0.9857 |
    | count | 0.9821 | 0.9914 |

    **Line: met** (each type at or above 0.85).
  - **Leak check: not void.** Shuffled labels give 0.4967, 0.5188 and 0.4839 (the void line was 0.60).
  - **The word codes, the same probe:**

    | Type | AUROC | Recall at 10% false positives | State's lead in AUROC |
    |---|---|---|---|
    | comparative | 0.9895 | 0.9886 | 0.0045 |
    | superlative | 0.9662 | 0.9314 | 0.0228 |
    | count | 0.9789 | 0.9857 | 0.0032 |

    The state leads on all three types, but only by a little.
  - **Transfer** (the count probe at the gate's 10% threshold, on 0054's 10,492 refused turns):
    - it flags 2,076;
    - of the 544 that say "how many" or "number of", it flags 502 (92.3%);
    - 24.2% of the flagged turns say one of those words.
    
    The other 1,574 flagged turns are unlabelled: they could be count questions worded otherwise, or the loose
    threshold on a background where count is rare. Not measured.
  - **Time:** the state's median a question was 51.55 to 73.93 ms across the logged runs, and the card was used for
    about 25 minutes in all.
- **Not verified here:**
  - grouping on the state without labels (the next step);
  - what the 1,574 flagged turns without the count words are;
  - the state on the host's annotated prompt (the states were read on the bare frame).
- **Found on the way:**
  - **The information was never missing.** With labels to train on, the word codes separate the three forms almost
    as well as the state does (0.966 to 0.990). So 0122's failure came from its grouping, not from the codes: with no
    labels, the nearest-centroid rule followed names and topics.
  - **The next grouping is the real test,** and it needs no card time: the states of all 14,000 Mintaka questions
    (0122's 1,200 planted ones among them) and of the 10,492 background refusals are already stored.
    - Hidden states share a large common direction, so the grouping should centre them (or standardise them on dev)
      before using cosine.
    - 0122's threshold grid was set for the word codes, so the state needs its own grid, chosen on dev.
  - **One run of the loop ended without writing its log line** after chunk 47 (cause not found). Chunk 48 was rerun
    by hand. The read checks that every question's id is in order, and the check passed.
- **Questions:**
  - Merge `cowork/0123`, and record H-A18 as supported (the supervised probe)?
  - The order its line points to: regroup the refusals on the state, CPU only, with 0122's planted types and line,
    and the word codes as the baseline.
