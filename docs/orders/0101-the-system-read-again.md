# 0101 — The system read again on a fixed sample: where the questions are lost, and what the refusals cost
status: open (Code A, after 0100)
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: 2026-12-04 by Nick ("after 0100") · hypothesis: none of its own (the system paper: H-E14, H-E15, H-E16)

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
2. **Two languages, a set with gold Wikidata ids:** Mintaka, 400 English questions and the same 400 in French. If it
   is not on the machine from 0055's audit, it is a download: Nick's yes, its size and licence first.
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

## Acceptance (pre-registered)
- **The regression check first:** the arm with the flags of 2026-11-10 gives the verdicts of that day on these ids.
  Any difference is listed with its cause (the cache, a changed Wikidata value, code); more than 2% of a set's ids
  without a traced cause stops the read.
- **Then against now, question by question:** every changed verdict with the flag or the order behind it.
- **0054's line, read again:** wrong among spoken at most 1%, with its interval, set by set. A set over the line is
  said so; the counts are small and the interval is printed.
- **Reported, no gate:** the funnel a set; the answered share; the two advantages; the refusal rates 10 times and
  100 times need; French beside English on Mintaka's same questions.
- **What may be said afterwards:** "N times cheaper on the questions it answers" only with the answered share in
  the same sentence; "blended" only as computed here. Nothing above what the table shows.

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

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
