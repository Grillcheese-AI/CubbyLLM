# 0084 - A refused plan gets more tries: the gate picks among the seat's samples, or tells it why
status: closed, killed (Cowork, 2026-12-24: bench 3 is read; `sample` spoke one new wrong answer on WebQuestions, which is the kill line; `feedback` is +0 on all three benches; the seat stays at one plan and both arms stay off). Before that: review (Code A, 2026-12-15: benches 1 and 2 read on Nick's card time; `sample` +68 right on the held split with 0 wrong, at 2.41x the median time: between the kill and the gate; `feedback` +0; the live eight's four stay answered; bench 3, WebQuestions, is due on Colab, Cowork's)
written: 2026-11-25 by Cowork, after Seed-Prover (arXiv 2507.23726) · approved: 2026-11-25 by Nick ("yes") · hypothesis: H-E15 (the emitter never copies a name or a number)

## Why
Today the programs seat writes one plan per question, greedily, and the gate disposes of it. When the gate refuses,
the host's levers run (lever 4 asks a source for a relation, lever 6 aliases the question's word, the siblings tier
tries a property's other wording, the walk gets one repair), but the seat itself is never asked again. On 0081's read
of the gen-3 held split (seed 7, 600 questions, the served adapter, `exp_0081_r17_s7_2026-11-24.json`, arm A), the
seat's single plan was answered on 198 and refused on 402: 265 by coverage, 91 retrieval exhausted, 39 ambiguous, 6
with no plan and 1 unknown relation, with 0 wrong.

Seed-Prover (ByteDance Seed AI4Math, 2025) refines each Lean proof over several rounds with the compiler's feedback,
and H-E19 already measured why that can pay here: on the 236 word problems the right answer was among the beam's
finished paths for 0.496 of the questions, while picking one by the model's own score reached 0.309. In the knowledge
loop the picker is not a score but the gate itself, which is exact, so more of the seat's own plans could turn
refusals into answers at no training cost. Two ways are tried:
- **resample:** after a refusal, more plans drawn from the seat, each disposed of in turn, the first certified spoken;
- **feedback:** the gate's reason written back into the seat's prompt, then one more plan. The adapter was never
  trained on such a line, so this reads whether it can use one at all.

More tries are also more chances to certify a wrong plan, so the wrong-answer lines are the gate's first clause.

- **What it brings CubbyLLM:** questions the seat's first plan misses get answered from its second or third, still
  checked by the same gate, with no new training.
- **Over a conventional model:** a model's second try is judged by the same model; here every try is disposed of by
  the store and the VM, so the extra tries cannot buy a wrong answer the gate would not have spoken anyway.
- **What it does for you:** fewer "I can't answer that" on questions Cubby's records do hold.

## Build
1. **The flag** `CB_SEAT_RETRY` = `off` (default), `sample` or `feedback`. Off is byte-identical to today (pinned by a
   test).
2. **Where:** in the ask loop, after the seat's first plan is refused by the gate (any refusal reason but an
   ambiguity the asker must settle), on top of 0083's `_ask` change.
   - **`sample`:** `Cubby450mEmitter.emit_samples` draws K = 4 plans in one batched decode, at temperature 0.7 and
     top-k 40 (the step vote's settings), seeded by the question. Each distinct plan, in the order drawn, goes
     through `learn_and_answer` exactly as the first one did; the first certified is spoken, with the try's index in
     the record.
   - **`feedback`:** one host-written line after the question, fixed before the run and recorded in the report:
     the refusal reason and the plan's relations (for example "Refused: the plan does not cover the question
     (relations: birth date)."); then one greedy plan, disposed of the same way.
   - A try that repeats a plan already disposed of is not run again.
3. **The benches,** each arm on the same rows, the card named in every log (home card or Colab, where grilly2 0.1.0
   runs the seat):
   - the gen-3 held split, seed 7 (600), as 0081 read it (arm `off` = 0081's arm A, rerun on the same build);
   - H-E15's live eight, one loop per arm, `--ask --web off`, the everyday table off (H-E15's condition);
   - WebQuestions' test (2,032) with order 0066's four checks on, the set where Cubby says the most and where its
     wrong answers are (0054: 62 spoken, 1 wrong and 2 debatable).

## Acceptance (pre-registered)
- **Tests:** off is byte-identical; a sampled plan goes through the same disposer; a repeated plan is not run twice;
  the feedback line is written as fixed; the try index is in the record.
- **Numbers to report, per arm and set:** spoken, right, wrong (every changed answer read by hand), refused by reason;
  how many answers came from which try; the median and p95 time per question, and per refused question.
- **Gate:**
  - **Wrong answers:** none new on any set. On WebQuestions, every answer that differs from `off` is read; one more
    wrong or debatable answer fails the gate.
  - **The held split:** `sample` or `feedback` right on at least 30 more of the 600 than `off` (+5 points).
  - **The live eight:** the four `off` answers stay answered.
  - **Time:** the median per question at most 1.5x `off`'s.
- **Kill:** under +2 points on the held split for both arms, or any new wrong answer on any set. The seat then stays
  at one plan.
- **If `feedback` gains and `sample` does not:** the next step is training the seat on feedback rows (refused plan,
  reason, the plan that certified), its own order.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- The gate does not change: `plan_verify`, coverage, the levers, the walk and the VM dispose of every try exactly as
  of the first. A try only proposes.
- **Held-out discipline** (the hypothesis file, section 0): K = 4, temperature 0.7, top-k 40 and the feedback line are
  fixed here, before any read; nothing is chosen on the sets read.
- No training, no new adapter: the served programs adapter as it is (or P, if Nick has made 0082's adapter the served
  one by then; name the one used).
- The home card is shared: check the inbox before a long run.
- Logs: `validation/logs/exp_0084_*_<date>.json`, with no local paths in committed files.

## Out of scope
- Training on feedback rows (a follow-up, above).
- 0081's open question (the question's own words in the plan, or coverage reading lever 6 in reverse).
- The arithmetic step loop (0078's vote already samples tries).
- Turning the flag on where a person talks to Cubby: Nick's call, after the report.

## Report
<!-- Claude Code fills this in, then sets status: review -->
**The build (Code A, 2026-12-15).** The three benches wait for card time (below).
- **Commits:** `7d71aac` (the build, the benches, the smoke run), and the read's (this Report and its two logs).
- **Files:**
  - `cubbyllm/reasoning/seat_retry.py` (new, WIRED). `mode()`, `retryable(reason)` (any refusal but a `clarify`
    route of `sleep.ROUTES`: `ambiguous_relation`, `ambiguous_hop`, `time_mismatch`, `time_undated`), `proposals`,
    `first_certified` (the search over any disposer) and `in_loop` (the ask loop's hook).
  - `cubbyllm/reasoning/ask.py`: two lines after the first plan's walk, for the seat's own plan only (not a remembered
    plan, not a host restatement). Off: not entered.
  - `validation/exp_0084_r17.py` (new): the held split. Arm `off` is 0081's arm A (`CB_EMIT_TRIE=off`), rerun. Greedy
    is deterministic, so all three arms share the first plan and its walk, and differ only in the tries after it.
    Each arm's time is the first plan's plus its own tries. `--read <log>` prints the pre-registered lines.
  - `validation/exp_0081_live.py`: `--flag CB_SEAT_RETRY` (the live eight, -> `exp_0084_live_<date>.json`, each row
    with the loop's `retry` record).
  - `validation/system_eval/run_c.py`: a record keeps `retry` when there is one, and the meta keeps `seat_retry`
    when the flag is on. WebQuestions runs with `--seat grilly2` (the live seat behind `SlotEmitter`).
- **Fixed before any read** (in `seat_retry.py`):
  - **sample:** K = 4, temperature 0.7, top-k 40, seeded by the question (crc32 of its lower-cased words). The
    programs seat's `emit_samples` through `SlotEmitter`, so a sample with a copied literal or an unknown slot is
    dropped, as the first plan would be.
  - **feedback:** the question, a newline, then `Refused: <reason> (relations: <the plan's relations>).` The reasons
    as written:

    | reason | the line says |
    |---|---|
    | plan_does_not_cover_question | the plan does not cover the question |
    | retrieval_exhausted | no fact was found along the plan |
    | unknown_relation | no held relation answers to the plan's wording |
    | seed_is_relation | the plan's seed is a word of its relation, not a name |
    | name_left_over | a name in the question is not in the plan |
    | answer_type_mismatch | the plan ends on the wrong kind of answer |
    | any other | the plan was not certified |

  - A try whose plan (relations and seed, normalized) was already disposed of is logged as `repeat` and not walked.
    The record's `retry`: the mode, the first refusal, each try (index, plan, seed, reason), `answered_by` and the
    time. When nothing certifies, the first plan's record stands unchanged.
- **Tests:**
  - `tests/reasoning/test_seat_retry_0084.py` (14): off and an unknown value leave the record as before and ask the
    seat once; a sampled plan is walked by the same gate and the first certified is spoken with its index; a repeat
    is not walked; the feedback line is the fixed one, after the question; the clarify refusals are not retried;
    nothing certified leaves the first refusal and plan; a seat that cannot sample proposes nothing. Two mutations
    (repeats walked; the record not restored) each fail them.
  - `tests/validation/test_exp_0084_r17.py` (4): the arms share the first walk; an answered or clarify first plan
    is never retried; the read's counts, new wrongs, gate and kill.
  - The full suite: 2954 passed, 58 skipped (after moving the bench's three imports to their new homes, which `test_shim_count` caught).
- **Smoke run** (home card, 6 rows of the split, `--tag _smoke`, scratch log): the bench runs end to end. The seat is
  S0 (`emitter/cubby450m_v12e_w_step_cont`, the served one; 0082's P is not served). The first plan took 2.3 s (the
  first question 7.7 s, the load). On the 4 refused rows the tries added 3.8-6.0 s (`sample`) and 2.7-3.1 s
  (`feedback`) a row; none certified.
  - Most samples at 0.7 repeated the greedy plan (10 of 16 tries).
  - The feedback plans bound the feedback line's own words as relations ("plan", "where", "is born"), which the
    order's Why foresaw (the adapter never saw such a line).
  - Six rows say nothing about the right and wrong lines. **The time line looks hard to meet, though:** about 2/3
    of the split is refused and retryable (0081: 402 of 600), and a retried row took 2.3-3.6x the first plan's
    time here. So the median per question would be a retried row's, at about 2-3x `off`'s, against the gate's
    1.5x. That would leave the arms between the kill and the gate even with +30 right. Said before the run, so
    the line is not read after it.
- **Measured** (home card, RX 6750 XT, on Nick's "yes" of 2026-12-15, with the other sessions idle; the seat S0,
  `CB_EMIT_TRIE=off`):
  - **Bench 1, the held split** (`validation/logs/exp_0084_r17_s7_2026-12-15.json`; 600 rows, seed 7, all arms in
    one pass; 77 minutes). Arm `off` reproduces 0081's arm A exactly, reason by reason.

    | | off | sample | feedback |
    |---|---|---|---|
    | right | 198 | **266 (+68, +11.3 points)** | 198 (+0) |
    | wrong | 0 | 0 | 0 |
    | refused: plan_does_not_cover_question | 265 | 215 | 265 |
    | refused: retrieval_exhausted | 91 | 74 | 91 |
    | refused: ambiguous_relation (not retried) | 39 | 39 | 39 |
    | refused: no plan | 6 | 6 | 6 |
    | refused: unknown_relation | 1 | 0 | 1 |
    | answers by try (0 = the first plan) | 198 | 198, 23, 22, 16, 7 | 198 |
    | time a question, median / p95 | 2.33 / 3.10 s | 5.62 / 8.31 s (2.41x) | 5.03 / 10.67 s (2.16x) |
    | time a refused question, median / p95 | 2.34 / 3.18 s | 6.17 / 8.84 s | 5.37 / 11.22 s |

    - All 68 answers `sample` added match the record's gold exactly; read by hand down the list. They were 50
      coverage refusals, 17 retrieval exhausted and 1 unknown relation. Most are a birth-date wording the first
      plan named awkwardly (`date, year`, `current birth date`) and a sample named plainly (`born`, `birth date`).
    - `sample`: 357 rows retried, 1,428 tries; 619 repeated a plan already disposed of (43%, not walked) and 68
      certified.
    - `feedback`: 357 tries, none certified (241 coverage refusals, 114 no plan, 2 ambiguous). The plans bind the
      line's own words as relations, as in the smoke run.
  - **Bench 2, H-E15's live eight** (`validation/logs/exp_0084_live_2026-12-15.json`; `--ask --web off`, the everyday
    table off, one fresh loop per arm, as 0081 ran them). In every arm the four `off` answers stay answered (Margaret
    Trudeau, United States, Jim Haslam, Marie Curie's profile), and the four others stay refused.
    - `sample` drew only repeats and other uncovered plans for those four.
    - `feedback`'s plans repeated the line ("plan", "not covered") or wrote none.
    - Refused turns took 5.2-11.2 s against 2.3-3.2 s.
  - **Against the lines:**
    - wrong answers: none new on either set, so the line holds (bench 3's reading is still owed);
    - the held split: `sample` +68, so the line holds (>= +30); `feedback` +0;
    - the live eight: the four stay answered, so the line holds;
    - **time: the median is 2.41x (`sample`) and 2.16x (`feedback`), so the line fails (<= 1.5x).**
    - **Kill: not reached** (`sample` is past +12 and nothing new is wrong).
    - So the arms land **between the kill and the gate**, as written before the run.
- **Not verified here:** bench 3 (WebQuestions' 2,032 with 0066's checks: the wrong-answer line on the set where
  Cubby says the most). By Cowork's ruling it runs only if bench 1 did not kill, and on Colab. Bench 1 did not
  kill, so it is due there. `run_c.py --seat grilly2` keeps each record's `retry` for it.
- **Found on the way:**
  - The time goes into the batched decode of K = 4 rows: about 3-4 s for each retried question on this card.
    Nearly half its rows repeat the greedy plan.
  - `feedback` gains nothing from the served adapter as it is. The order's follow-up (training on feedback rows) is
    what it would need, but the order wrote that follow-up for the case where `feedback` gains and `sample` does
    not, which is not this one.
- **Questions:**
  - Bench 3 on Colab: whose notebook, and when.
  - Whether a gain of +11 points at 2.4x the time is worth a line of its own. Moving the 1.5x line after this
    read would move a line after seeing it, so that is Cowork's and Nick's.
- **2026-12-23 (order 0151): which Cubby these numbers describe.** Bench 3 doesn't boot a preset: it loads its own seat (`SEAT`: `base450m_cont` with the `v12e` emitter). Since 2026-12-18 16:30 the served base is `base450m_entity_0109`, so bench 3 measures the earlier seat. It isn't changed here (0151's constraint).
- **Bench 3, read** (Code A, 2026-12-24; on the home card under Cowork's go, from a clean worktree at `f987315`,
  three nights' worth: night 1 stopped by the free-memory line, night 2 cut at 04:04 by the machine's unclean
  restart, the last 91 run by day 12:49 to 12:59, the same line resuming each arm):
  [`bench3_0084_2026-12-24.json`](../../validation/logs/bench3_0084_2026-12-24.json). WebQuestions' test, 2,032
  questions an arm. The seat is `base450m_cont` with the `v12e` emitter (not the served preset, as noted above).

  | arm | right | unmatched (spoken, not the gold) | refused | spoken |
  |---|---|---|---|---|
  | `off` | 54 | 16 | 1,962 | 70 |
  | `sample` | 56 | 17 | 1,959 | 73 |
  | `feedback` | 54 | 16 | 1,962 | 70 |

  - **Every spoken answer that differs from `off`, read by hand** (the gate's rule):
    - `feedback`: none differ.
    - `sample`: three. "what capital of austria?" Vienna, right; "what capital city of brazil?" Brasília, right.
    - **`sample`, one wrong:** "when does the vietnam war end?" answered **2017-09-28** (gold 1970s; `off` refused
      it, `no_plan`). The sampled plan "ending" walked the live source's "2017-09-28 is the end time of vietnam war",
      read from Q30607886, an instance of Q5398426 (television series): the 2017 documentary series *The Vietnam
      War*, not the war. The extra try bought a plan that covers the question, and the name went to the wrong item.
  - **Against the lines:** the gate's "none new wrong on any set" fails for `sample`, and the kill's "any new wrong
    answer on any set" is reached for `sample` (it was +68 on the held split in bench 1). `feedback` adds nothing
    here (+0, as in benches 1 and 2). The verdict on the order is Cowork's.
  - **What the wrong answer shows** (found on the way, not fixed here): the name "vietnam war", lowercased, went
    to a television series whose label it is, with an end time, ahead of the war ("ending" asks for an end time,
    and the series has one). Not checked here: how the war's own item states its end, and why the resolver ranked
    the series first. It may belong with 0153's shared-name work; that is Cowork's to place.

- **Verdict** (Cowork, 2026-12-24): **closed, killed.**
  - `sample` reaches the kill, "any new wrong answer on any set", with one answer of 2,032. The line was written
    before the runs and is held: the +68 on the held split doesn't buy it back.
  - `feedback` gained nothing on any bench (+0, +0, +0), so the feedback-rows training named in the acceptance has
    no case.
  - **The seat stays at one plan.** Both arms stay off, and no preset turns them on.
  - **What the wrong answer was:** a name placed on the wrong item (the 2017 documentary series, not the war). It is
    the third wrong answer this week that comes from a shared name, after 0152's two (Siam, Gambie). The extra try
    didn't make the error; it found a plan that reached it.
  - **What may come later, as a new order with new sets, not a re-read of this one:** sampling again once shared
    names have their own rule. Bench 3's row goes to that order as evidence.
