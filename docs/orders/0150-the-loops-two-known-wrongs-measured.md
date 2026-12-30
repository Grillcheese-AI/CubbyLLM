# 0150 — The loop's two known wrongs, measured: the subject taken from the wrong word, and a present fact said "at one point"
status: done (Cowork, 2026-12-23 21:43: accepted as read, both rows checked; it sized both faults and found a third, the relation taken as the subject on 44 of 120 date questions); taker: Code C; a measurement, no change to the loop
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

- **Amendment (Cowork, 2026-12-23 20:16; before the read):**
  - **B2 is 50, in two strata of 25,** each its own row, sampled by the hash as before:
    - **by statements:** every statement on the relation has an end time. Capital and currency as near half each
      as the store allows (12 and 11); official language wherever it qualifies (2);
    - **by the state's end:** a truthy dissolution date (P576), and the relation's best statement has no end time
      (9 capital, 8 currency, 8 official language).
    - Both facts (dissolved; every statement ended) are recorded on every B2 question. An ended value said plainly
      in the present is a wrong in both. "As of", "at one point" and refused are counted apart.
  - **B's subject is scored** from the trace, as in A. B's table is over the questions placed on the right item;
    the rest are counted beside, never as tier results. The state's name need not name one item; the namesake
    count is recorded.
  - **The title class:**
    - a title-bearing statement is required (P411, P97 or P39), with the title word not a given name (P735);
    - widened to Prince / Princess / Duke / Duchess / Emperor / Sultan / Cardinal / Lord / Lady / Sir;
    - marked by eye, before the read, where the title word is a name: "St. Clair Augustine Mulholland" and
      "Sultan bin Turki II bin Abdulaziz Al Saud" (`title_is_name`). Reported with and without them; none
      removed.
  - **The trap two ways** (any word; the last word). Asked back is the loop's `clarify`.
  - **The interpreter** is the brain's Python (grilly2), recorded in the log.
  - **The set, re-pinned:** sha256 `f492a2d686ca33391923435b24217ad5a44afe9ba2570c6687052137becd54b5`.

- **Amendment 2 (Cowork, 2026-12-23 20:27; before either read): two rows on the same pinned set, each read once.**
  - **Row 1, the served preset as mounted (the order's subject; read first):** no store, live Wikidata through the
    source's cache in master's data root.
  - **Row 2, the same with the store mounted** (`CB_WD_STORE=1`): how much of each fault the store removes.
  - **The rules, fixed before the read:**
    - **A changed fact is not a wrong:** an answer that matches what the loop fetched live for the right item, and
      not the store's, is counted apart, both values recorded;
    - **a network failure is not a refusal:** a turn the network failed is retried once, then counted "no answer
      (network)"; the set is not run again;
    - **a 403 or 429 from the API stops the read.**
  - **The preset is cubby-stack's built-in `cubby`** (`base450m_entity_0109`, with `cubby450m_s0_entity` as emitter
    and talk adapter, its nine flags), checked against `stack.py` at boot. It is not `talk_modes_0118`'s copy of
    2026-12-10, which boots `base450m_cont` with `v12e`, and which 0017's bench used.
  - **`CUBBY_DATA` is master's `standin/data/out`:** the lock and the Wikidata cache.
  - **The interpreter is the brain's Python.** 0017's bench ran under the same one, by inference: under the main
    venv the seat fails and plans no seed, and run 2's history has seeds.
    **Corrected (Cowork, 22:03, from Code A):** the inference was wrong in its premise. 0017's runs were in
    the main venv on `base450m_cont`, which loads there (so its seeds); 0150's are in the stack's Python on the entity
    seat, which fails in the main venv with `emit_error`.
  - **The Report gives the two rows side by side, per class:** the subject placed right, wrong or asked back; the
    answer right, wrong or refused; the wrong answers that were certified.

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
  questions, sha256 `a105b8e7…ba03` (the first registration, superseded before any read by the amendment's set, `f492a2d686ca33391923435b24217ad5a44afe9ba2570c6687052137becd54b5`), pinned in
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
- **The served row's dry run (the same four):**
  - First made with `CUBBY_DATA` at master's root rather than its data root. The source missed its cache, and the
    server wrote `host.key`, `wikikg/` and `wikidata_cache/` (34 files) into Code A's folder. All three are moved
    out (they were mine, from 20:05 to 20:30); that run is void.
  - Rerun at master's data root, it reproduces 0017's run 2 exactly: "ancien" certified Marseille, "bau"
    certified Takarazuka, Seoul "at one point", the Soviet Union refused.
- **Read once a row, 2026-12-23, from a clean worktree at `a3878b8`** (its only changes: the two rows' logs):
  - **row 1, the served preset as mounted** (no store, live Wikidata through master's cache): 20:40 to 21:00;
    879 live calls, 0 failed, 0 refused, 0 retried;
  - **row 2, the store mounted:** 21:00 to 21:20; 182 calls, 0 failed.
  - Both under the brain's Python, with cubby-stack's `cubby` preset (`base450m_entity_0109`,
    `cubby450m_s0_entity`), its arguments and flags recorded in each row's `.meta.json`.
  - Set sha256 `f492a2d6…54b5`.
  - **Row 2's meta says `dirty: True`, row 1's `False`.** What was dirty is row 1's own output: its three log files,
    untracked in the worktree's `validation/logs/` when row 2 started. No tracked file differed from `a3878b8`.
  - Logs: `validation/logs/loop_wrongs_0150_{served,store}_2026-12-23.{jsonl,score.json,meta.json}`.
- **0017's runs booted the harness's copy of the preset** (`talk_modes_0118`, `base450m_cont` with `v12e`), not
  the served seat. Order 0151 takes it.
- **A, the subject (240). Rows 1 and 2 are identical, 240 of 240 (the same seed and answer):**

  | class | subject right / wrong / no seed | seed is a word of the name | answer right / wrong / refused | **certified wrong** |
  |---|---|---|---|---|
  | epithet | 5 / 29 / 6 | 28 | 0 / 0 / 40 | **0** |
  | ordinal | 3 / 28 / 9 | 20 | 3 / 1 / 36 | **1** |
  | particle | 15 / 22 / 3 | 12 | 7 / 1 / 32 | **1** |
  | title | 4 / 33 / 3 | 29 | 1 / 2 / 37 | **2** |
  | title, without the 2 marked | 4 / 32 / 2 | — | 1 / 2 / 35 | **2** |
  | short shared surname | 15 / 23 / 2 | 13 | 5 / 1 / 34 | **1** |
  | **control** | 20 / 14 / 6 | 4 | 8 / 0 / 32 | **0** |

  - **"Subject wrong" is as registered:** the seed is not a label or alias of the item. It counts two faults:
    - **the order's fault, a word of the name seeded** ("younger", "ancien", "elder", "walker", "alexander").
      The five classes have 12 to 29 of 40; the control has 4;
    - **a second fault, the relation seeded as the subject:** "date of birth" is the seed on 44 of the 120 date
      questions, refused with `plan_does_not_cover_question`. It appears in every class, the control
      included.
  - **Asked back: 0** in both rows.
  - **All 5 certified wrongs came from a wrong word of the name, answered with another item's value fetched
    live:**
    - "George Herbert Walker III": seeded "walker", answered Southgate (the store: St. Louis);
    - "Joseph-Gaspard de Maniban": seeded "joseph", answered Nazareth (Toulouse);
    - "Duke Alexander Petrovich of Oldenburg" and "Duke Carl Alexander of Württemberg": both seeded "alexander",
      both answered Gloversville (Saint Petersburg; Stuttgart);
    - "Ava Roth": seeded "ava", answered Lower Austria (Montreal).
  - **The control has none.**
  - Changed facts: 0. Network no-answers: 0.
- **B, the tier.** Each subject is placed by the trace; the counts are over the questions placed on the right
  item:

  | class | row | placed | plain | "as of" | "at one point" | refused | **wrong (all certified)** |
  |---|---|---|---|---|---|---|---|
  | B1, current (100) | served | 100 | 51 | 0 | **23** | 26 | **0** |
  | | store | 94 (6 asked back) | 52 | 0 | **23** | 19 | **0** |
  | B2, by statements (25) | served | 25 | 5 | 0 | 0 | 20 | **5** |
  | | store | 25 | 5 | 1 | 0 | 19 | **5** |
  | B2, by the state's end (25) | served | 25 | 9 | 0 | 7 | 9 | **9** |
  | | store | 24 (1 asked back) | 9 | 1 | 7 | 7 | **9** |

  - **B1:**
    - **every "at one point" is a capital: 23 of the 34 capitals**, the same 23 in both rows ("Brussels was a
      capital of Belgium at one point.", Lima, Yaoundé, Kigali, Libreville…). No currency or language was said
      that way;
    - every value said was right: 0 wrong. Of the 19 states that also hold an ended value, none was said;
    - in row 2, 15 of the 23 were answered with nothing fetched live, and were still "at one point".
  - **B2: an ended value said plainly in the present, 14 a row, all certified:**
    - 5 currencies by statements ("Quelle est la monnaie de république de Venise ?" → Venetian lira; Travancore
      rupee; Newfoundland dollar);
    - 9 by the state's end (the Kuban Soviet Republic → Russian; British Cameroons → British West African
      pound; Qara Qoyunlu → Tenge).
    - The values are the store's own; the wrong is the tense.
- **What the store changes: almost nothing.**
  - A is identical: a name the store holds for many items gives none of them, and the live source then answers
    the word ("Southgate is the place of birth of walker").
  - B1 keeps its 23 "at one point". It gains 6 asked back: a country's name the store shares, such as "France".
  - B2's wrongs are unchanged.
  - **So mounting the store is not the fix for either fault, on this set.**
- **The dry runs, for the record:**
  - With the store and no cache (`CUBBY_DATA` at master's root, void), South Korea had come back "As of 2025".
    With the cache at the right data root, the cached live answer is the one said. Not investigated further.
- **Not verified here:** why the relation is seeded as the subject on date questions (a planning fault, separate
  from this order's two). The fixes are out of scope.
