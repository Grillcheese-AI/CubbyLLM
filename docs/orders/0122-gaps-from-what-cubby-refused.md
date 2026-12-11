# 0122 â€” Gaps found in what Cubby refused: refused turns grouped by their words, a second source of gaps for 0049
status: review (Cowork, 2026-12-10: the kill line is hit (no type found); merging and H-A17's verdict wait for Nick); taker: Cowork, on `cowork/0122`
written: 2026-12-10 by Cowork Â· approved: 2026-12-10 by Nick ("yes", after the review of AURA Hilbert's Layer Matrix, which grouped its low-confidence residuals into "concepts") Â· hypothesis: H-A17 (new, `docs/hypotheses/03_A_memory_and_forgetting.md`); for H-A15 (0049)

## Why
0049's gap finder keys a failure by the **skill signature** of the program the trunk wrote (`selfimprove/signature.py`:
its relation words, language, hops, arithmetic, kernel, direction). A turn refused before any program exists
(`cubby:NoPlan`, an emit error) has no relation and no shape, so every such refusal falls into the same few keys,
whatever it asked; a gap the signature cannot express is never seen. AURA Hilbert (2025) kept its low-confidence
signals in a buffer and grouped them into new "concepts" (its own demonstration: one cluster of 45 of 55 residuals,
with no task measure). This order takes the idea, not the code: Cubby groups the **words** of the turns it refused,
and each group that keeps coming back becomes a candidate for 0049's probe, which still decides whether it is a gap.
- **What it brings:** Cubby sees what it keeps failing at even when the failure leaves no program behind ("which is
  older...", "how many..."), so the self-improvement loop has something to work on.
- **Over a conventional model:** a model's failures disappear into its logs until a person reads them; here they are
  grouped as they happen, described by their own words, and tested for whether practice would help.
- **In plain words:** Cubby keeps a list of the kinds of questions it keeps saying "I don't know" to, so it knows what
  to learn next.

## Build
1. **What is grouped:** each turn with a refusal record (its Maasdam code: `NoPlan`, `RelationMissing`,
   `NotCertified`, ...) or whose vote did not reach m of k (0078). The turn's text stays off the repo; logs hold ids.
2. **The encoding:** the served word table's codes (`affect/tone_read.Codes`, the qFHRR table; no neural encoder),
   one row a turn, grouped within each refusal code.
3. **The grouping, online:** a turn joins the nearest group whose centroid it matches above a threshold with a margin
   over the next best (the centroid-and-margin rule of the Semantic Block Codes paper), else it starts a group; a group
   under 20 turns after a set window lapses (20 is 0049's `min_failures`). The threshold and margin are chosen on the
   stream's first part and written down before the read.
4. **A group's description,** for the owner's audit view: its most distinctive words (TF-IDF against all refused
   turns), its refusal codes, its size, first and last seen. No model writes it.
5. **Hand-off:** a group of 20 or more becomes a candidate key `group:<id>` in 0049's `GapFinder`, and the same probe
   decides it (H-S5's learning progress); the shuffled family must still never pass.
6. `validation/exp_0122_gap_groups.py` (STANDALONE) and the module beside 0049's (`selfimprove/groups.py`), behind
   `CB_SELFIMPROVE` as 0049 is.

## Acceptance (pre-registered; on 0049's stream, train splits only)
- **Planted gaps the signature cannot express:** Mintaka's comparative, superlative and count questions (its own
  `complexityType` labels, known by construction), each checked first to be refused by today's emitter.
- **Line:** for each planted type, one group holds at least 70% of its refused turns at a purity of at least 0.8, by
  the night 0049 would have flagged it; groups with no planted cause at most as many as the planted ones; every
  group's probe outcome reported; the shuffled family never a gap.
- **Kill:** a planted type not found, or false groups outnumbering planted ones.
- **Reported:** how many signature keys the same refusals fall into (0049's view, side by side); the encoding's time a
  turn; each group's description.

### Amended before the read (Cowork, 2026-12-10, building it; no planted turn grouped yet)
- **The stream.** 0049's stream holds none of the planted types: it took Mintaka's 960 questions with one forward
  link, and comparative, superlative and count questions have none. So the planted turns are 400 of each type from
  Mintaka train in English (seed 122), run through 0054's arm C at home (`run_c.py --seat grilly2`, the programs seat
  0054 froze: `cubby450m_v12e_w_step_cont`, hash `ebc0c041f4dab4a2`; online, the VM certifying), and only those it
  refuses are grouped. The background is real: every turn 0054's arm C refused on SimpleQA, NQ, WebQ and AA (10,510).
- **Dev and gate.** Every turn is dev or gate by its id's hash (half each). The threshold (0.20, 0.25, 0.30, 0.35),
  the margin (0, 0.02) and the window (2,000, 5,000) are chosen on dev by the mean over the three types of the share of
  each type's refused turns in its best group, with that group's purity at least 0.8; ties to the higher threshold.
  The gate's read runs once. An exploratory grouping of the background alone (no planted turn, no label) showed that
  0.4 and above form almost no group, which set this grid.
- **What a false group is.** With real refusals as background, groups with no planted cause are expected: they are
  what Cubby really keeps refusing ("month day year", "who sings the theme song", "Colombia municipality founded"), so
  they are described and counted, not called false. The noise control is the background with its words shuffled
  across turns (each turn keeps its length): groups formed there are false. **Kill (amended):** a planted type not
  found by the line above, or the shuffled background forming at least half as many groups as the real one.
- **Across refusal codes, not within each.** The preflight's 20 planted turns were refused under three codes (12
  `no_plan`, 5 `name_unresolved`, 3 `relation_missing`), so grouping within a code would cap a type below 70% by
  construction. Turns are grouped across codes; each group's codes go into its description.
- **The probe.** The hand-off to 0049's `GapFinder` is built and tested, not run here: its probe trains an adapter
  (Colab), so each group's probe outcome waits for 0049's next stream run.

## Constraints
- Rules in `CLAUDE.md` hold. Grouping proposes; 0049's probe decides; nothing trains or serves on a group directly.
  Turn text never in the repo. AURA's code is not ported.

## Out of scope
- Acting on groups from live use, which have no golds to probe (a lookup queue, the owner's board): listed only.
- Encrypting records: CubbyLLM already has it (`cubby_serve/records/envelope.py`, Ed25519 then AES-256-GCM, order 0064's
  addendum and 0076); wiring it onto the serve path stays in 0064.

## Report
- **Commits:** `1f802ac`, `fffd693` and this one, on `cowork/0122` (local, not pushed).
- **Files:**
  - `cubbyllm/selfimprove/groups.py` (new, STANDALONE): `Rule`, `Grouper` (`add`, `groups`, `candidates`, and
    `failures`, which returns the ledger's shape so 0049's `GapFinder` takes a Grouper) and `describe`.
  - `validation/exp_0122_gap_groups.py` (the read).
  - `validation/system_eval/bench.py` and `run_c.py` (the `mintaka0122` bench).
  - `tests/test_selfimprove_groups_0122.py`.
  - The log `validation/logs/exp_0122_2026-12-10.json` (numbers only).
  - The groups' descriptions are off the repo, at `<data>/selfimprove/groups_0122_2026-12-10.json`.
- **Tests:** 6 new (join and separate, codes apart, margin, lapse, the hand-off to `GapFinder`, describe). With
  the self-improvement, guards, package and local-paths suites: 42 passed.
- **Measured** (this machine; the planted run on grilly2; the read on the CPU, 6 threads):
  - **The planted turns:** 1,200 questions (400 of each type) went through arm C in 4,246.8 s, and **all 1,200
    were refused**: `no_plan` 832, `relation_missing` 197, `name_unresolved` 149, `fact_missing` 15,
    `not_certified` 3, `walk_failed` 3, `other:profile` 1.
  - **The background:** 0054's arm C refused 10,492 turns, not the 10,510 the amendment says (that count was mine
    and wrong): SimpleQA 4,320, NQ 3,598, WebQ 1,974, AA 600.
  - **Encoding:** 0.191 ms a turn.
  - **Dev grid** (16 settings): the best mean share was 0.1077, at threshold 0.30, margin 0, window 5,000
    (comparative 0, superlative 0.169, count 0.154), so that setting was chosen. No setting put more than 18% of any
    type in one group at purity 0.8.
  - **Gate** (207 comparative, 211 superlative and 205 count refused turns, among 5,283 background ones): 28 groups,
    with 1,544 turns lapsed.
    - **Comparative: not found.** No group reaches purity 0.8 for it.
    - **Superlative: not found.** Its best group holds 35 of 211 (16.6%), in a group of 42 at purity 0.83.
    - **Count: not found.** No group reaches purity 0.8. Its largest group holds 75 of 205 (37%), at purity 0.56.
  - **Noise control:** the shuffled background formed 11 groups, against 14 real groups with no planted majority.
    That is at least half, so by the script's count this is the kill's second count. **Corrected after the board's
    review (2026-12-10):** the amendment says "as many groups as the real one", and the script (committed before
    the read) counted only the groups that are all background or have no majority (14). Against all 28 gate groups,
    or the 25 with a background majority, 11 is under half, so this second count depends on the denominator and is
    not claimed.
  - **Line: not met. Kill: hit,** on the first count alone (no type found), whatever the control's denominator.
    Grouping refused turns by the served word table's codes doesn't find the planted types.
  - **Reported:**
    - The planted refusals fall under 7 refusal codes (above). The log's `signature_keys: 1` holds by construction
      (the script signs an empty string, not the turn), so 0049's side-by-side view was **not measured**.
    - Each group's description is off the repo. In words: the gate's groups are topics (dates, schools and
      colleges, songs, awards and prizes, TV episodes, film roles, a region of Colombia, languages, currencies, the
      Olympics), and one is a form ("how many", 133 turns).
    - The probe was not run (the amendment).
- **Not verified here:** the probe's outcome on any group (0049's next stream run); any encoder other than the served
  word table.
- **Found on the way:**
  - **The background asks the same forms.** By a rough word check, 302 of the gate's 5,283 background turns ask "how
    many" or "number of", and 762 carry a superlative word (-est, most, least, first, last). The purity line counts
    them as noise. A look after the read (descriptive, not a re-score): in the "how many" group, 53 of its 57
    background turns are count questions too, so 128 of its 133 turns have the count form. Even counted that way,
    count's best group holds 37% of the type and superlative's 17%, under the 70% line, so the outcome stands.
  - **Comparatives carry no common marker:** only 79 of the 207 hold "-er than", "more", "less" or "fewer".
  - **Why the codes follow topic:** they are IDF-weighted, so the words that mark a question's form ("how many",
    "-est", "more") weigh little against names and topic words. A possibility (a note, not an order) is to group on
    the question's form instead: its wh-word and function words, with names and content words masked.
  - **The grouper forms groups of 20 or more from shuffled words** at these thresholds, so a group existing is not
    evidence by itself. Its description has to be read.
  - **0049's signature can't key a refusal with no program** (checked after the board's review):
    `selfimprove/signature.py` reads the reference program, or else the attempt. A `no_plan` refusal on real traffic
    has neither, so every one of them gets the same key. That is 832 of the 1,200 planted refusals. T1's stream had
    reference programs, so this doesn't explain T1's empty night.
  - **The grid's time grows with the threshold** (7 s to 160 s on dev's ~5,800 turns), because more groups are
    compared per turn.
- **Questions:**
  - Merge `cowork/0122` into master? It adds the grouper (STANDALONE, nothing served changes) and the `mintaka0122`
    bench.
  - H-A17's verdict: FALSIFIED for the served word table's codes, recorded on merge.
