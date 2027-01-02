# 0190 — Can Cubby read the news itself? Facts from a snippet and a precursor checked, at 450M and at 1B
status: in progress (Code C, 2027-01-02 06:38: item 0 only, nothing built, on Nick's "yes" that day to start it ahead of 0025's step B); approved (Cowork, 2026-12-30 22:32, on Nick's direction that day); taker: Code C, with 0189's item 0, for the harness and the 450M's read; the 1B's read when the trunk exists (0182); next: item 0, with nothing built
written: 2026-12-30 by Cowork · follows: 0189 (the signal and its ledger), 0182 (the 1B's probes) · hypothesis: none yet (item 0 proposes one)

## Why
Nick (2026-12-30) pasted a second outline from Gemini: a fixed set of news snippets, read by the 450M and by a 1B
checkpoint, to measure whether Cubby's own model can do what the first outline gave to a language model: pull a
fact out of a snippet with its source, and say whether the evidence shows a named precursor. Nick: "we will use
cubby instead".
- **This is the question 0189 left open.** 0189 takes no pattern from a model. But a model of Cubby's own may
  propose a fact from a text, if the host checks it against that text. That is the lab's rule applied to news: the
  model proposes, the host disposes, the VM decides.
- **What it brings:** if Cubby's own model can read a headline into a checked fact, the ledger fills from text and
  not only from GDELT's codes. If it can't at 450M, we know what the 1B has to earn.
- **Advantage over conventional models:** a chat model summarises the news in its own words. Here each fact names
  the snippet it came from, and one whose words aren't in that snippet is refused.
- **In plain words:** Cubby reads a headline, writes down who did what, and shows where it read it.

## Taken from the outline, and changed
- **Taken:** one fixed set, read by both checkpoints with the same decoding and no live call during a read; the split
  by kind of event, so the held kinds are never seen while tuning; a trivial word-overlap baseline in the same run;
  the two modes, free and grammar-masked, so a gain in meaning is told apart from a gain in brackets.
- **Changed:**
  - **No Brave text in the set.** The outline freezes Brave's titles and excerpts to disk; 0189 forbids it. The
    snippets come from sources we may keep: the archive's own headlines and descriptions, official notices, and
    whatever 0025's item 0 finds we may keep.
  - **The set and its labels are Cowork's,** from one brief, as from 0180 on. The outline's "frontier model drafts
    the labels" is what Cowork already does. Nick may read 20 of the held labels if he wishes.
  - **Grounding is checked on the words, not on the source's number.** The outline accepts a fact if it names an
    allowed source. Here each slot's words must be found in the snippet it names, or the fact is refused.
  - **More rows.** On 60 held rows a difference of 8 points is within chance. The held set has 300.
  - **No figure from the outline enters this order:** not its margins, and not the measurements it quotes for the
    450M. Item 0 takes each from the logs or the hypotheses file.

## Build (Code C)
0. **First, with nothing built.** Put to Cowork:
   - the ops. `ASSERT_FACT` and `ENTAIL_PRECURSOR` are the outline's names. Say what CubeLang and the VM have today
     for a fact with its source and for a three-way check (seen, contradicted, unknown), and what would be new;
   - whether the emitter can decode under a grammar's mask today, on grilly2, and what it costs;
   - the 450M's measured numbers this order may quote, each with its log;
   - the kinds of event, from 0189's closed list: which have enough text in what we may keep.
1. **The harness** (`validation/bench_0190.py`): reads a frozen set; no network. For each row, the model proposes
   one fact with its source, then one three-way judgment of the row's precursor claim. The host checks the form and
   the words against the snippet. Greedy decoding. Both modes. The overlap baseline in the same run.
2. **The reads:** the 450M now, on the count set and then once on the held set. The 1B the same way when it exists,
   on the same rows, with nothing retuned for it.

## The sets (Cowork's)
- One brief, written after item 0: 400 rows, each a bundle of two snippets from sources we may keep, a precursor
  claim, the fact's slots and the three-way label. 100 to count and tune on, from two kinds of event; 300 held, from
  three other kinds, 100 a kind. The held set stays off the PC until the floors are pinned.
- The rows are in the form the harness reads (0181's lesson), and each fact's slots are words of its snippet.

## Acceptance (pre-registered)
- **Kill: a fact accepted whose words are not in the snippet it names, one.** Certified is not correct; this is
  the least the host can check.
- **Kill: a judgment of "seen" or "contradicted" that names no snippet of its row, one accepted.**
- **The 450M's lines:** the fact's slots and the three-way judgment, each at or above its floor on the held set
  (70% of the count's rate on the held size, rounded down), in the masked mode.
- **Against the baseline:** the 450M's three-way judgments beat the overlap baseline on the held rows, by a paired
  sign test at 0.05, one-sided. If not, the order says so: Cubby's model does not read better than counting words.
- **The 1B against the 450M,** when it exists: the same paired test on the same held rows, in each mode. Reported
  with the speed and the memory on the home card.
- **Reported, no line:** the free mode; each kind of event; every refused fact with its reason.
- A missed line stays missed. Nothing is re-scored.

## Constraints
- The rules in `CLAUDE.md` hold. No outside model at any step of a read. No network in a read.
- Nothing of a Brave result is in a set, a log or a note.
- The card's rules hold: the lock, a note before and after, the free memory in the before-note.
- Every flag stays off for users.

## Out of scope
- Forecasts from these facts: 0026. The signal: 0189. Training or tuning a model for this: its own order, if the
  450M's result calls for it.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
  - Item 0 (2027-01-02, nothing built): `validation/logs/item0_0190_2027-01-02.md`: the ops today and what would be
    new, the mask on grilly2 and its cost, the 450M's numbers with their logs, and the text we may keep by kind.
- **Not verified here:**
- **Found on the way:**
- **Questions:**
