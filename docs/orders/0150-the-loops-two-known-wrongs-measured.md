# 0150 — The loop's two known wrongs, measured: the subject taken from the wrong word, and a present fact said "at one point"
status: in progress (Code C, 2026-12-23); taker: Code C; a measurement, no change to the loop
written: 2026-12-23 by Cowork · follows: 0017 (its review found both), 0147 (which will change code near here) · hypothesis: H-E15 (the host places every entity), H-F2 (its M3, temporal worlds)

## Why
0017's review found two faults in the ask loop itself, and nothing has sized them.
- **The subject from the wrong word.** "Pieter Brueghel l'Ancien" was seeded as "ancien" and the loop answered
  Marseille; "Sabine Bau" was seeded as "bau" and it answered Takarazuka. Both answers were certified. The store
  held the right values. Certified is not correct.
- **A present fact said "at one point."** Twelve capitals that are current lost their plain "yes" because the loop
  read them as values that change.

**What it brings:** these are wrong or weakened answers to ordinary questions in the served loop today. Knowing how
often each happens, and on which kind of name or fact, says which fix is worth an order and what it must be tested
on.

## Build (Code C)
A bench and one read. The loop is not changed (0147 will work near this code).
- **A, the subject (about 240 questions):** people whose label carries an epithet, an ordinal, a particle or a
  title, or a short surname that is itself another item's label, plus a control class of plain two-word names.
  Forty a class, English and French alternating. Each label names exactly one item in the store. Half ask the
  place of birth, half the date.
  - Scored: the subject's item right, wrong or asked back (read from the loop's trace); the answer right, wrong
    or refused, against the store.
  - Recorded beside: whether a word of the label is itself another item's label.
- **B, the tier (about 150 questions):** 100 on facts the store holds as current (a sovereign state's capital,
  currency or official language, exactly one best statement with no end date), and 50 on former states whose
  statements on that relation have all ended, asked in the present.
  - Scored: said plainly, "as of," "at one point," or refused; and the value against the store.
  - A wrong: a value that isn't the store's; or an ended value said plainly in the present.
- **Sampling** by a hash of the class and the item's id, the set hashed and pinned before the read. Truth comes only
  from the store.
- **The read:** once, through the board's path as 0017's bench, the served preset with the store, a fresh chat
  store, from a clean worktree.

## Acceptance (pre-registered)
It's a measurement, so there is no pass line. The read is accepted when:
- the set's sha256 was recorded before the read, and it was read once;
- every class reports its counts and five examples;
- the Report says, per class, how many wrong answers were certified.

## Constraints
- No change to the loop, the store or the served preset.
- Wikidata only (CC0). No model supplies truth.

## Out of scope
- The fixes. Each gets its own order after this read, tested on a fresh set of Cowork's.

## Report
- **The set, registered before the read:** `set.jsonl` in `$CUBBY_DATASETS/benches/loop_wrongs_0150/`, 390
  questions, sha256 `a105b8e789ba4ea204aa22d7e6a442a8bbcfd0639d0a4e73c97009c41230ba03`, pinned in
  `validation/bench_loop_wrongs_0150.py`.
  - A: 6 classes of 40, each 10 a cell (EN/FR × place/date).
  - B1: 100 (capital 34, currency 33, official language 33).
  - B2: 50 (17 / 17 / 16).
- **Where the build departs from the plan, each put to Cowork before the read:**
  - **B2's "ended":** by statements' own end dates alone, too few qualify (106 former states on capital, 19 on
    currency, 2 on official language). So a former state counts when it has a truthy dissolution date (P576) or
    every statement on the relation has an end time. Which rule applied is recorded: 47 by P576, 3 by statements.
  - **B's subject need not name one item.** It is not what B measures, and nearly every country's name is shared
    in full Wikidata ("France" is 50 items). The namesake count is recorded beside.
  - **The title class:**
    - kept only when the item holds a title-bearing statement (canonization P411, noble title P97 or office P39)
      and the title word is not one of its given names (P735). Without this, "Reine Davies" and "Pope Yeatman"
      came in;
    - widened to Prince / Princess / Duke / Emperor / Sultan / Cardinal / Lord / Lady / Sir, else it ran out at
      15;
    - some noise is left ("St. Clair Augustine Mulholland" and "Sultan bin Turki II" carry names that are not
      titles).
  - **The trap, recorded two ways:**
    - any word of the label that is another item's label; nearly all labels have one ("de", "II", a first
      name);
    - the last word only (both of 0017's seeds were the last word). The control's last word is no item's label by
      construction.
  - **The asked-back signal** is the loop's `clarify`.
- **The dry run, on four questions not in the set,** under the brain's Python (the main venv has no grilly2, and
  the seat fails there with `emit_error`):
  - Brueghel l'Ancien was seeded "ancien" and Sabine Bau "bau". Both are now refused ("retrieval_exhausted"), not
    certified as in 0017's run 2.
  - South Korea: "As of 2025, Seoul" (the store mounted).
  - The Soviet Union: refused ("asked in the present, it ended in 1991").
