# 0122 — Gaps found in what Cubby refused: refused turns grouped by their words, a second source of gaps for 0049
status: approved (Nick: "yes"); taker: Cowork (as 0113 and 0116), unless Nick names a Code session
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes", after the review of AURA Hilbert's Layer Matrix, which grouped its low-confidence residuals into "concepts") · hypothesis: H-A17 (new, `docs/hypotheses/03_A_memory_and_forgetting.md`); for H-A15 (0049)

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

## Constraints
- Rules in `CLAUDE.md` hold. Grouping proposes; 0049's probe decides; nothing trains or serves on a group directly.
  Turn text never in the repo. AURA's code is not ported.

## Out of scope
- Acting on groups from live use, which have no golds to probe (a lookup queue, the owner's board): listed only.
- Encrypting records: CubbyLLM already has it (`cubby_serve/records/envelope.py`, Ed25519 then AES-256-GCM, order 0064's
  addendum and 0076); wiring it onto the serve path stays in 0064.

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
