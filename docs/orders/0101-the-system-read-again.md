# 0101 — The system read again on a fixed sample: where the questions are lost, and what the refusals cost
status: done (Cowork's review, 2026-12-14: the count accepted, 52 of 400 and 250 of 2,000 single the gold out, printed beside 51%; moved ahead of 0100 by Nick on 2026-12-12)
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
- **Commits:** this one (the status was `8194c6c`). Step 8's notebook is `3e60da5`, `b2592b8`, `c49e692` and `edf18d4`,
  from another session.
- **Files:** all STANDALONE, under `validation/`. Nothing in `cubbyllm/` or `cubby_serve/` changed.
  - The sample and the sets:
    - `system_eval/sample_0101.py`: steps 1 and 2.
    - `system_eval/bench.py`: Mintaka's dev split, in English and in its own French (`mintaka_en`, `mintaka_fr`).
    - `system_eval/run_c.py`: those two sets, and `--note`, a JSON object merged into every record and the meta.
      Without it, the output is unchanged.
  - The read, the cost and step 8:
    - `system_eval/read_0101.py`: the regression, then against now, the funnel, wrong among spoken, French beside
      English. It also reads a namesake list ruled "asked back".
    - `system_eval/cost_0101.py`: step 5.
    - `system_eval/swap_0101.py`: step 8's ids, prompts, preflight and moved ids.
  - Step 7:
    - `system_eval/ceiling_0101.py` and `system_eval/ceiling_read_0101.py`: the ceiling.
    - `fact_store/audit_store.py`: hands 0055's audit the store's records in the live API's shape.
    - `fact_store/audit.py`: one fix, under Found on the way.
  - `tests/validation/test_system_read_0101.py`: 18 tests.
  - The logs, all dated 2026-12-12:
    - `sample_0101` (the ids);
    - `system_read_0101`, with `_reads` and `_regression`;
    - `cost_0101`;
    - `ceiling_0101`, with `_to_read` (the 40 for Cowork);
    - `swap_0101_preflight` (step 8: the swap and the trained arm).
  - Off the repo, under `<data>/system_eval/run_0101/`: every arm's records, the programs, the ceiling's rows.
- **Tests:** 18 new. The full suite: 2,883 passed, 58 skipped (Triton, flex and the card), in 6 min 22 s.
- **Read this first: the store ran without its cold tier until 19:04.** That is the first item under Found on the
  way. Every number below comes from the rerun on the whole store:
  - the arms `then_s`, `now_s` and `trained`, 20:02 to 20:27;
  - the ceiling, 20:02 to 20:26.

  The first pass, on the thin store, is kept off the repo. Against it, the rerun changes one record (webq:1529) and
  nothing in the ceiling's classes.
- **Measured.** The CPU at home, at most 6 threads; no card; no model API.
  - **Where the programs came from.** The arms are arm C with the programs seat written ahead of time:
    - Colab's programs of 2026-11-10 wherever that prompt was seen;
    - the torch seat on the CPU for the 751 new prompts, with the same adapter and base. On the 181 preflight prompts,
      178 programs are the same as Colab's and the plans are 133 = 133.

    No arm met a prompt without a program.
  - **The regression check: passes, with every difference traced.** The arm with 2026-11-10's flags gives that day's
    records on SimpleQA 399/400, NQ 399/400 and WebQ 391/400 (2.25%). All 11 differences are traced, none is untraced,
    so the read goes on (`system_read_0101_regression_2026-12-12.json`):
    - **7 WebQ come from commit `4f2263a2`** (2026-11-27, no order, no flag). It reads a trailing participle or
      preposition as the question's predicate. Bisected with the same VM: its parent gives 2026-11-10's records, and
      it gives today's.
    - **3 come from the data folder or the live source's cache:** nq:1211, simpleqa:1682 and webq:2004. 2026-11-10's
      commit with 2026-11-10's VM gives today's result. webq:2004 went from refused to right.
    - **1 is the run's own state:** webq:89, a "self" answer that quotes the loop's counters.
    - The rerun on the whole store gives the same 11, so the cold tier is not their cause.
  - **Then against now:** 1 verdict changed in 1,200, webq:1529 "where did emperor constantine die?".
    - Then: "Aquileia", read wrong. It comes from Constantine II, found by an alias.
    - Now, with 0066's `CB_ALIAS_OPEN`: a namesake asked back, 4 items, **Constantine the Great listed first**.
    - "Asked back, the likely item missing" (Cowork's count): **0** on the whole store. On the thin store it was 1,
      the same id; see Found on the way.
  - **The funnel** (now, the whole store; the seconds are the walk's mean, the seat's 2.121 s a prompt is not in them):

    | Set | no plan | host refused | walk failed | fact missing | namesake asked | other | spoken | s a question |
    |---|---|---|---|---|---|---|---|---|
    | SimpleQA | 349 | 35 | 6 | 10 | 0 | 0 | 0 | 0.120 |
    | NQ | 307 | 45 | 27 | 17 | 3 | 0 | 1 | 0.139 |
    | WebQ | 211 | 88 | 45 | 22 | 6 | 10 | 18 | 0.194 |
    | Mintaka EN | 287 | 63 | 35 | 12 | 1 | 1 | 1 | 0.167 |
    | Mintaka FR | 322 | 66 | 1 | 8 | 0 | 0 | 3 | 0.148 |

    - "other" is 10 profiles or questions about Cubby, which are not fact answers.
    - On WebQ, 17 of the 18 spoken answers come from the everyday table and 1 from the 450M.
    - Proposers by step are in the log (`by_proposer`).
  - **0054's line, wrong among spoken at most 1%** (Wilson 95%):

    | Set | Spoken | Matched | Read right | Wrong | Wrong of spoken | Interval | 1% |
    |---|---|---|---|---|---|---|---|
    | SimpleQA | 0 | | | | | | nothing spoken |
    | NQ | 1 | 1 | 0 | 0 | 0 | [0, 0.7935] | open |
    | WebQ | 18 | 15 | 3 | 0 | 0 | [0, 0.1759] | open |
    | Mintaka EN | 1 | 1 | 0 | 0 | 0 | [0, 0.7935] | open |
    | Mintaka FR | 3 | 3 | 0 | 0 | 0 | [0, 0.5615] | open |

    - "Open" means no wrong answer, but the interval still crosses 1%.
    - The arm with 2026-11-10's flags is the same, except WebQ: 1 wrong of 19 (Aquileia), [0.0094, 0.2464], not met.
  - **French beside English, Mintaka's same 400:** 1 spoken in both (the same answer), 2 in French only, 0 in English
    only, 397 in neither. French more often has no plan: 322 against 287.
  - **The answered share:** SimpleQA 0, NQ 0.0025, WebQ 0.045, Mintaka EN 0.0025, Mintaka FR 0.0075. The refusal
    rates are 1, 0.9975, 0.955, 0.9975 and 0.9925.
  - **The cost.** Inputs:
    - the prices Cowork read on 2026-12-12, from the pages cited in the log;
    - 117 W, Intel's maximum rating for the CPU alone, not measured;
    - 0.07753 USD a kWh (Hydro-Québec Rate D's second block, at the Bank of Canada's rate);
    - tokens counted with Cubby's BPE;
    - a question's local cost is its measured walk plus 2.121 s of seat for every question that reached the seat.

    The two headline models are 0054's F arm's own (`cost_0101_2026-12-12.json`):

    | Set (answered share) | gpt-6.3-astra: answered / blended | Claude Opus 5.5: answered / blended | refusals 10 times needs (astra, Opus 5.5) |
    |---|---|---|---|
    | SimpleQA (0) | none / 0.983 | none / 0.966 | 0.082, 0.065 |
    | NQ (0.0025) | 260.8 / 0.978 | 130.4 / 0.955 | 0.075, 0.051 |
    | WebQ (0.045) | 70.0 / 1.022 | 35.0 / 0.998 | 0.076, 0.053 |
    | Mintaka EN (0.0025) | 181.4 / 0.977 | 90.7 / 0.952 | 0.074, 0.048 |
    | Mintaka FR (0.0075) | 36.9 / 0.983 | 18.4 / 0.960 | 0.076, 0.051 |

    - "Answered" is how many times cheaper Cubby is on the questions it answers itself, shown beside the answered
      share; a wrong answer would be charged as a frontier call.
    - "Blended" is 1 / (c + refused + wrong), where c is Cubby's local cost of a question over the frontier's.
    - **100 times is out of reach on every set at any refusal rate.** c alone is 0.018 to 0.052 for these two models,
      above the 0.01 that 100 times needs.
    - The five other models are in the log as context. Against the cheapest, gpt-6-luna, the answered advantage is 0.5
      to 3.3 times: below 1, so Cubby is the dearer, on WebQ (0.9) and Mintaka FR (0.5).
    - The price-free bound, any price: blended is at most 1 / (refused + wrong), that is SimpleQA 1.000, NQ 1.003,
      WebQ 1.047, Mintaka EN 1.003, Mintaka FR 1.008.
  - **Step 6, the yardstick:** `sample_0101_2026-12-12.json` (the ids) plus `read_0101.py --then <arm> --now <arm>`
    is the read that 0082, 0084 and 0087 run. `swap_0101.py moved` lists the ids that move between "no plan" and a
    plan.
  - **The ceiling: an upper bound, "if every plan were right"; never a system result** (`ceiling_0101_2026-12-12.json`).
    Mintaka dev, from the store only; the 2,000 took 957 s, so the back-then-forward search ran on all of them.
    - **On the 400:** the store reaches 204 (51.0%, [46.1, 55.9]). A plan can express 131 of them today (32.8%,
      [28.3, 37.5]): one hop and two hops forward.
    - **On the 2,000:** it reaches 1,029 (51.5%, [49.3, 53.6]), and a plan can express 674 (33.7%, [31.7, 35.8]).
    - **Where the gold is the only candidate** (after Cowork's hand read; `ceiling_unique_0101_2026-12-12.json`,
      `system_eval/ceiling_unique_0101.py`): "reached" means the gold is among the values the store links to a named
      item, so the 51% stays an upper bound. Beside it, the reached verdicts where a plan along the gold's own links
      answers the gold and nothing else: one value (the named item's property holds only the gold; read back, only
      the gold points at it by that property; two hops, one middle item and only the gold after it), or the one item
      the named items share (by the gold's own properties):
      - **the 400:** 52 (13.0%, [10.1, 16.7]), 45 by one value and 7 by a shared item; by class, on_item 47 of 104,
        on_item_rev 1 of 59, two_hops 4 of 41;
      - **the 2,000:** 250 (12.5%, [11.1, 14.0]), 225 and 25; on_item 207 of 539, on_item_rev 10 of 275, two_hops
        33 of 215.
      - Against Cowork's hand read of the 20 reached: 18 agree. Two differ by the rule: the Carrington Event's
        "instance of" holds two values (solar storm, geomagnetic storm), so it is not single here; LeBron James's
        "drafted by" holds only the Cavaliers, so it is single here though the question asks for his 2018 team (the
        rule asks whether a link singles the gold out, not whether it is the question's link). A first pass let a
        two-hop chain's middle hold many items, and "the things on the Moon, their 'facet of'" singled out Apollo 17:
        now each hop holds one value.
    - The questions whose gold the question itself names are kept apart, never counted as reached: 126 of the
      2,000 and 25 of the 400 (comparisons such as "who has won more, A or B"). 0ade0502 ("LeBron James or Kevin Durant?") is
      one of them; its line in the to-read log says so (`kept_apart`).
    - By class, on the 400 and the 2,000:

      | Class | 400 | 2,000 |
      |---|---|---|
      | `on_item` | 112 | 573 |
      | `on_item_rev` | 59 | 280 |
      | `two_hops` | 41 | 215 (160 forward-forward, 55 back-forward) |
      | `elsewhere` | 61 | 317 |
      | `not_found` | 63 | 330 |
      | `not_a_value` (yes/no: not measured) | 64 | 285 |

    - **By type, reached on the 2,000:** intersection 174/200, ordinal 169/200, difference 151/200, superlative
      136/200, generic 269/400, multihop 106/200, count 21/200, comparative 3/200; yes/no: not measured (200: a yes or
      no is outside the ceiling by definition, though some are decided by one or two statements). The intervals are in
      the log.
    - **A question naming two items** (the 2,000): 322 of them are reached, and in 56 the gold is linked to both.
    - **The names, per named item** (2,000): found by name in the question 73.3% in English and 66.3% in French.
      Every named item found: 65.6% [63.4, 67.6] in English, 56.5% [54.3, 58.6] in French.
    - **Crossed with the funnel, the 400:**
      - of the 112 `on_item`: 64 had no plan, 16 refused by the host, 14 failed walks, 7 facts missing, 1 spoken;
      - of the 59 `on_item_rev`: 43 had no plan;
      - of the 41 `two_hops`: 29 had no plan.

      The loss in reach is the proposer's, as 0054 found.
    - **Counted apart, never in the ceiling:**
      - paths only through a shared value: 170;
      - only through a number: 167;
      - only through a place: 18;
      - a gold held only by a qualifier: 25.
    - **The 40 verdicts for Cowork to read** are in `ceiling_0101_to_read_2026-12-12.jsonl`, each with Mintaka's gold
      beside it. I pre-read the 20 reached ones: each statement states the gold. The pre-reads of earlier passes found
      the four flaws fixed under Found on the way.
  - **What a plan can say today** (from the code):

    | Shape | Today | Where |
    |---|---|---|
    | one hop | yes | `TripleIndex.hop` (`index.py:96-116`); `WdStoreWorld._query("skey")` (`wd_store_world.py:215-219`) |
    | a hop read backwards | no | the store has it (`pointing_at`, `_Index.by_object`), but no plan says it (`planner.py:276-277`: subject = entity) |
    | qualifier | in part | `_AS_OF` (`pipeline.py:97, 471-472`): a year picks among values, never the answer |
    | two hops | yes, from the seat only | `ask_recall.py:102`; `plan_verify.py:628-637` |
    | count | no | "how many" sets only the answer's kind (`plan_verify.py:445-514`) |
    | comparison | no | the VM's `COMPARE` is integer-only (`plan_verify.py:76-79`) |

  - **Step 8, the swap: the pairing does not hold.** S0 (`cubby450m_v12e_w_step_cont`) was run on 0109's entity
    base, with export sha256 `85805f51…` (checkpoint `e2ff8d49…`), against today's base `81a45418…`.
    - On the 181 preflight prompts (the 200 ids less 19 the host settles first), today's base writes a plan for 133;
      the entity base for **0**.
    - The entity base writes program shells no host reads (`implements IServiceCollection`, `use v7`).
    - **The swap arm stops**, as the order says. 0048's guard lives only in the grilly2 seat, and the torch seat
      checks no base, so nothing was lifted and nothing served changed.
  - **Step 8, the trained arm** (`cubby450m_s0_entity`, Nick's Colab run):
    - **Preflight:** 124 plans against 133, so it runs. Only 19 of the 181 programs are the same as today's.
    - **On every id**, beside the served arm (`swap_0101_preflight_2026-12-12.json`, `trained_arm_read`):

      | Set | to a plan | back to no plan | spoken (trained / served) | wrong (trained / served) | walk s (trained / served) |
      |---|---|---|---|---|---|
      | SimpleQA | 13 | 27 | 0 / 0 | 0 / 0 | 0.121 / 0.120 |
      | NQ | 50 | 25 | 1 / 1 | 0 / 0 | 0.246 / 0.139 |
      | WebQ | 48 | 42 | 18 / 18 | **1** / 0 | 0.467 / 0.194 |
      | Mintaka EN | 32 | 38 | 1 / 1 | 0 / 0 | 0.294 / 0.167 |
      | Mintaka FR | 27 | 53 | 3 / 3 | 0 / 0 | 0.142 / 0.148 |

      The seat takes 2.279 s a prompt on the entity base, against 2.121.
    - **The wrong answer, webq:1746**, "where is burundi country?":
      - **Said:** "Burundi was a country of burundi at one point." The gold is Africa, and I read it wrong.
      - **Plan:** seed burundi, hop country. The served arm refuses it (the plan does not cover the question).
      - **What went wrong:** the walk read the store's self-statement "Burundi is the country of Burundi", the gate
        let it through, and "at one point" was added for an undated fact. 2026-11-10's "The Beers of Europe was a
        part of germany at one point." was read wrong the same way.
    - **Against the rule:** two sets move more ids to a plan than back (NQ and WebQ), but one wrong answer is added.
      **So the next step (an order to serve the entity base) does not follow.**
    - On the fit: the base reads entities better (0109), but this adapter, trained in one run, writes fewer plans on
      SimpleQA and in French.
- **Not verified here:**
  - Cowork's hand read of the 40 ceiling verdicts;
  - the machine's draw (117 W is a rating, not a measurement);
  - the trained adapter's pairing hash: `validation/adapter_base_hash.py` runs on grilly2, on the card. Not written.
  - The served grilly2 seat: the arms used the torch seat's programs, written ahead.
- **Found on the way:**
  - **The store ran without its cold tier from the remount until 19:04.**
    - **What happened:** the cold tier is 45M items and 972M statements. The store reads it from the folder its own
      `cold_dir.txt` names (a local file). That file still named the data volume's old letter, so the folder was
      missing, and nothing said so.
    - **The cost of a missing chunk:** a `labels` batch with one unreadable id fails whole. `WdStoreWorld._labels`
      (`cubbyllm/worlds/wd_store_world.py:129-136`) keeps only the strings it gets back, so a large item lost every
      fact whose value is an item. Constantine the Great kept 4 facts of 78: no kind and no place of death. So 0066's
      namesake rule left him out, and webq:1529 listed three other Constantines.
    - **Fixed locally:** `cold_dir.txt` now names the folder's new place (the old file is kept beside it), and all
      three sessions were told.
    - **Proposed, for an order:** a failed batch is split, or said, rather than read as "no labels"; or a check that
      the cold tier answers, before a run. Flag-gated, since it changes what is served.
  - **`4f2263a2`** (2026-11-27, "Unify board chat…") changed question parsing with no order and no flag. 7 WebQ ids
    moved.
  - **The ceiling, fixed after the hand pre-reads:**
    - **Pass 1:** kind and place links ("country", "contains") made the first or the back hop, joining almost any two
      items. They are kept out now.
    - **Pass 2:** two more joins of that kind:
      - a property page was the middle of a path;
      - a hub was read back (Delaware ← the US → Biden). P150 and P2670 joined the list.
    - **Pass 3:** "How many Constitutions have been enacted in Brazil?" (7) was reached through Brazil's unemployment
      rate (7%) and its school age (7 years). Now a count needs a quantity with no unit, and a percentage counts only
      when a share is asked.
    - **0055's audit:** a Mintaka row whose answer the set keeps only as a `mention` had no gold. `all()` over an
      empty list counted it as yes or no, so 19 rows of 2,000 were `not_a_value`. Fixed in `fact_store/audit.py`;
      they are `not_found` now.
  - **The cost script** first mixed the "then" arm's wrong ids into today's sets. Fixed before any number was quoted.
  - **The trained arm's one wrong answer has two parts:** the gate lets the store's self-statement "X is the country
    of X" through, and "at one point" goes on an undated fact.
- **Questions:**
  1. **The silent `labels` failure.** Should it become an order: split a failed batch and say so, behind a flag?
  2. **The trained arm.** This read does not support an order to serve the entity base. Is a second recipe worth a
     run, for example one that keeps S0's plans on SimpleQA and in French?
