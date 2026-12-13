# 0101 — The system read again on a fixed sample: where the questions are lost, and what the refusals cost
status: in progress (Code A, 2026-12-12; moved ahead of 0100's steps 1 to 4 by Nick on 2026-12-12, "yes"; 0100 resumes after it)
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: 2026-12-04 by Nick ("after 0100") · amended: 2026-12-04 (step 7, the ceiling; Nick: "yes"); 2026-12-12 (step 8, an arm on 0109's entity base; Nick: "Swap the base, no training") · hypothesis: none of its own (the system paper: H-E14, H-E15, H-E16)

## Why
Nick brought an outside text on 2026-12-04 that calls the store "the biggest infrastructure blocker", now removed,
and puts a blended cost advantage above 100 times within reach. The record says otherwise:
- **The store is built and reaches little.** 0054's arm C with the full Wikidata store (2026-11-10, read by Cowork
  on 2026-11-11) spoke 6 of SimpleQA's 4,326 questions, 15 of NQ's 3,610 and 65 of WebQuestions' 2,032; wrong among
  spoken 0 of 6, 4 of 15 and 4 of 65. "No plan for 3,759 of 4,326 SimpleQA questions. The store no longer limits the
  count." The limit is the proposer: a question becoming a program.
- **A refusal that falls back to a paid model sets the blended number.** With r the share refused and c the local
  cost over the frontier's, the advantage is 1 / (r + c). At the text's own 29% refusals that is about 3.4 times
  however cheap the local side; 10 times needs under 10% refused, 100 times under 1%. On SimpleQA the system
  refused 99.9% at that read.
- **The whole system has not been read on these sets since 2026-11-12,** and the orders on the proposer (0082,
  0084, 0087) have no sample in common.

- **What it brings:** the blended cost as it is, with its curve; the step where each question is lost; and one fixed
  sample that every later order on the proposer is read against.
- **Over a conventional model:** a hosted model is priced by the answer, right or wrong. Here the cost is stated with
  what was refused and what the refusals cost.
- **In plain words:** how many public questions Cubby answers itself today, how many it hands off, and what that
  mix costs beside a frontier model.

## Build
Arm C of 0054 only, with its harness (`validation/system_eval/`); the CPU at home; no model API.
1. **A fixed sample, kept for every later read:** 400 questions a set from SimpleQA, NQ open and WebQuestions, by the
   smallest SHA-256 of `0101:<set>:<question id>`. Their verdicts of 2026-11-10 are on record, so then and now are
   compared question by question.
2. **Two languages, a set with gold Wikidata ids:** Mintaka, 400 questions of its dev split by the same rule
   (`0101:mintaka:<question id>`), each in English and in its own French. The test split is left alone, as in 0055's
   audit. No download: its files are on the machine since 0046 (2026-10-27; CC BY 4.0; off the repo).
3. **The system as served today:** master; the store on (`CB_WD_STORE=1`, `CB_WD_KINDS=1`, `CB_ANSWER_CLASS=1`);
   every flag whose order passed its gate since 2026-11-12, listed from the flag registry with its order; live
   Wikidata through the cache; the web off. One more arm with exactly the flags of 2026-11-10, for the regression
   check below.
4. **The funnel:** each question ends at one step, recorded: no plan; a plan the host refused; a walk that failed;
   the fact missing; a namesake asked back; spoken. With the proposer and the time.
5. **The cost, from measured numbers and published prices only:**
   - the local side: the measured seconds a question, and the card's power draw with the day's electricity rate;
     any other assumption (hardware written off over a time) is stated beside the number, not folded in;
   - the frontier side: the list price of the models 0054's F arm names, for a question's tokens and an answer of
     the gold's length, read from their price pages on the day (Cowork reads them and cites them);
   - **two numbers a set:** the advantage on the questions Cubby answers itself, with the answered share beside it;
     and the blended advantage at the measured refusal rate, each refusal paid at the frontier's price. A wrong
     spoken answer is counted as a cost, never as a saving.
   - **the curve:** the advantage against the refusal rate, with today's point for each set and the rates that 10
     times and 100 times need.
6. **The yardstick:** 0082, 0084 and 0087 each read their arm on these ids and report how the funnel moved.
7. **The ceiling, on the CPU, with no model** (added 2026-12-04; Nick: "yes"). Mintaka gives the Wikidata id of
   every item a question names, and of the gold when the gold is an item (1,229 of the dev split's 2,000; the rest
   are numbers, dates and yes or no). So the store can be asked what it would reach if every plan were right.
   - **The code is 0055's audit** (`validation/fact_store/audit.py`), read from the store in place of the live API.
     0055 amended its step 0 to read "from the dump" and reported it "not run yet". Here it runs on Mintaka's dev
     split: the 400 of step 2, and the whole 2,000 apart. The store only: no live Wikidata, no network.
   - **Per question, the first class that holds** (the audit's five, and one more):
     - `not_a_value`: the gold is yes or no, and no statement holds it;
     - `on_item`: a statement of a named item holds the gold, at any rank; a gold held only by a qualifier is
       flagged;
     - `on_item_rev`: the gold is an item, and one of its statements has a named item as its value;
     - `two_hops` (new): one item stands between a named item and the gold, forward then forward, or back then
       forward through the reverse index. The audit left two hops out, at about three minutes a question on the
       Query Service. A path through a value both point at (the same country, the same class) joins almost any two
       items: it is counted apart and never in the ceiling;
     - `elsewhere`: the gold is an item of the store, not reached;
     - `not_found`: a date, number or text gold that no statement of a named item holds.
   - **Every reached verdict names its statements** (item, property, value, rank), so it can be read by hand.
   - **By Mintaka's nine complexity types;** and where a question names two items, whether the gold is linked to
     both.
   - **The names, in both languages:** whether each named item is found by its name in the English question and in
     the French one, through the store's name index (0055's "name recall, EN and FR", also not run on the full
     store).
   - **What a plan can express today:** one hop, a hop read backwards, a qualifier, two hops, a count, a
     comparison; each stated from the code, with the file that holds it. The classes are then summed twice: all
     that the store reaches, and the part a plan can express.
   - **Crossed with the funnel of step 4, on the 400:** for each class, how many questions were spoken and where
     the others stopped. A question the store reaches in one hop and Cubby did not answer is the proposer's loss or
     the gate's; `two_hops` and `elsewhere` are the plan's shapes; `not_found` is the store's, and text is the lever
     there.
   - If the back-then-forward search takes more than an hour on the 2,000, it runs on the 400 only, and the report
     says so.

## Acceptance (pre-registered)
- **The regression check first:** the arm with the flags of 2026-11-10 gives the verdicts of that day on these ids.
  Any difference is listed with its cause (the cache, a changed Wikidata value, code); more than 2% of a set's ids
  without a traced cause stops the read.
- **Then against now, question by question:** every changed verdict with the flag or the order behind it.
- **0054's line, read again:** wrong among spoken at most 1%, with its interval, set by set. A set over the line is
  said so; the counts are small and the interval is printed.
- **Reported, no gate:** the funnel a set; the answered share; the two advantages; the refusal rates 10 times and
  100 times need; French beside English on Mintaka's same questions.
- **The ceiling (step 7):** printed as an upper bound wherever it appears ("if every plan were right"), never as a
  system result. By class and by complexity type, with intervals; no gate. Cowork reads 40 verdicts by hand before
  the table is quoted, 20 reached and 20 not; a reached verdict whose statement does not state the gold stops the
  table until its cause is fixed.
- **What may be said afterwards:** "N times cheaper on the questions it answers" only with the answered share in
  the same sentence; "blended" only as computed here; "the store reaches N%" only with "if every plan were right"
  beside it. Nothing above what the table shows.

## Constraints
- No model API is called. Frontier numbers are published ones, each opened and checked (the citation rule).
- Every number traces to a log; right, wrong and refused, with who proposed; "certified" is never written as
  "correct".
- The machine is shared: the CPU with 0095's and 0100's reads and 0099's timings; say in the inboxes before a run.
- Rules in `CLAUDE.md` hold. The sets stay off the repo where their licence asks.

## Out of scope
- Making the proposer better: 0082, 0084, 0087.
- The full 11,000-question rerun: after one of those lands, on Nick's word.
- A full Wikidata in HDT: not needed (Nick, 2026-12-04; the two tiers hold the dump's items and statements).
- 0054's C-oracle arm (a gold query turned by rule into a plan and run through the VM, on the sets that carry gold
  queries): the tighter bound, written into 0054 on 2026-11-11, with no result yet. It stays there; step 7 asks
  only what the store reaches.
- SimpleQA's and MKQA's parts of 0055's audit: they stay with 0055.
- Making the gate read spans: 0102 (proposed).

## Cowork's addendum (2026-12-12): step 8, an arm on 0109's entity base (Nick: "Swap the base, no training")

0054's "after" puts the loss in the proposer: with the store on, no plan for 3,759 of 4,326 SimpleQA questions. 0109's
continuation of the 450M (`more_A_slotb.pt`, step 9,071, 1.78B tokens, 30% of the draw Wikidata entity lines with
their facts) reads entities far better than today's base: held-out entity lines 3.97 -> 1.20, and the era of 63 of
82 pre-modern entities, where today's base places 0. A base that knows what a question's names are may write a plan
where today's writes none.

- **What it brings:** a direct read of whether the entity training moves Cubby's largest loss, the questions that
  never become a program.
- **Over a conventional model:** knowing more entities does not let Cubby say more from memory. It only helps it
  write the program; the VM still checks every fact against the store, so nothing the base holds is spoken.
- **In plain words:** we check whether Cubby, after training on Wikidata's entity descriptions, understands more of
  the questions it is asked.

**Build (Code A), after step 3's served arm:**

8. **The arm on the entity base.**
   - Export `more_A_slotb.pt` with `validation/export_base.py` (it loads `train_base` checkpoints, router included);
     its sha256 in the log. The checkpoint and the export stay off the repo.
   - The trunk loads that export with the adapters and flags of step 3's served arm. 0048's guard is lifted for this
     arm only, by an argument of 0101's bench, never by a serving flag or a variable serving reads. Every record of
     the arm names both bases and both hashes. Serving and the guard are unchanged.
   - **A preflight first, before any full run:** 50 ids a set from step 1 and 50 of Mintaka's English from step 2,
     the same 200 on both bases. On another base the programs adapter has written no program before (0048: S0 on
     `base450m`'s export). If the entity base writes a parseable program for fewer than half as many of the 200 as
     today's base, the arm stops and is reported as "the pairing does not hold". The next step is then S0's adapter
     trained on the entity base (0048: an adapter trains in minutes on Colab), on Nick's yes, read on the same ids.
     Colab's units are out until Tuesday 2026-12-15 (Nick, 2026-12-12: "try the swap first").
   - **The trained arm** (Nick, 2026-12-12: "a few credits left on another account for maybe 2-3 hours"): S0's
     start, data and recipe on the entity base, `cubby450m_s0_entity`, from `notebooks/emitter_entity_0101.ipynb`
     (Nick runs it on an A100 from his second account, whose Drive is full: it writes nothing to Drive, and the adapter
     comes home as `cubby450m_s0_entity.zip`, with the base's sha256 beside it). The base is exported at home, as the
     first bullet says, from `more_A_slotb.pt` (6.9 GB on Drive, owned by the second account).
     Only the base differs from S0. It records its own base, so 0048's guard holds for it once
     `validation/adapter_base_hash.py` writes the pairing's hash after one program. It is read on the same ids as the
     swap, beside it, with the same funnel. The swap's preflight still runs; if the swap stops there, the trained arm
     is read alone.
   - Otherwise the arm runs on every id of steps 1 and 2, English and French, and gives step 4's funnel.

**Acceptance (added, pre-registered):**
- **Reported, no gate:** per set, the arm's funnel beside the served arm's; the ids that move from no plan to a plan,
  and back, counted and listed; spoken, right by the normalizer and read wrong, with intervals; seconds a question.
- **How it is read:** the trained arm is the read of the base; the swap only shows whether today's adapter carries
  over. A loss in the swap shows that the pairing does not hold, not that the base is worse. The trained arm still
  differs from S0 in one way besides the base: its start (the Gate A adapter) was trained on today's base. If more ids move from no plan to a plan than back
  on at least two of the four sets (SimpleQA, NQ, WebQuestions, Mintaka in English) and no wrong answer is added,
  the next step is an order to serve the entity base, with its own gate.
- **Wrong:** any wrong spoken answer of the arm is read by cause, as 0054's eight were.
- **Nothing served changes.** The one training is the trained arm's adapter, on Colab, on Nick's run.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
