# 0152 — The tier: a current fact said plainly, an ended one never in the present
status: closed as read, not passed (Cowork, 2026-12-24); taker: Code C (2026-12-23)
written: 2026-12-23 by Cowork · follows: 0150 (which measured it), 0017 · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0150 read the served loop once on 150 questions about a state's capital, currency and official language.
- **Current facts are weakened.** Of 100 that the store holds as current, 51 were said plainly, 23 were said "at one
  point" (all capitals: Brussels, Lima, Yaoundé) and 26 were refused. No value was wrong.
- **Ended facts are said in the present, and certified.** Of 25 whose statements have all ended, 5 were said plainly
  in the present. Of 25 whose state itself has ended, 9 were. Certified is not correct.
- Mounting the store changed neither.

**What it brings:** the capital of Belgium is Brussels, said without a hedge. And a currency that stopped in 1797 is
never given as today's. A conventional model has no dates on its facts, so it can't tell the two apart; this one
holds the dates and should use them.

## Build (Code C)
Mechanisms only, on the statements' own dates. No list of relations, states or wordings.
1. **What is current.** Among a relation's statements for the subject, the current ones are those with no end time,
   taken at the best rank the store gives. A question in the present is answered from them, plainly or with "as of"
   and the date the source was read. Earlier statements don't weaken it.
2. **What has ended.** A statement with an end time has ended. So has every statement of a subject that itself has
   ended (a dissolution or end date on the item).
3. **An ended value is never said in the present.** Asked in the present, the reply gives it in the past with its
   end ("until 1797, the Venetian lira") when the end is held, and otherwise says that it ended and asks which time
   is meant.
4. **Behind one flag, off by default.** The served preset isn't changed by this order.
5. **Development is on 0150's set** (spent as a measurement). Rules written after a row was seen are counted and
   listed.

## Acceptance (pre-registered)
A fresh set from 0150's sampler, with a salt Cowork gives after the build is frozen. 0150's items are excluded. It
is pinned by hash and read once, on the served preset with the flag on.
- **Current facts (100: capital, currency, official language):**
  - said plainly or "as of," with the store's value: at least 80;
  - said "at one point": at most 2;
  - a wrong value: 0. **Kill: one.**
- **Ended facts (50: 25 by statements, 25 by the state's end), asked in the present:**
  - an ended value said in the present: 0. **Kill: one.**
  - given in the past, with its end or "at one point": at least 25.
- **Relations the build never saw** (head of state and head of government, 40 current and 20 ended): reported, with
  no coverage line. The two kills hold there too.
- **A fact that changed on live Wikidata since the store was written** is counted apart, with both values.
- **Regression:** 0150's A classes read again with the flag on give the same counts as with it off.

## Constraints
- Truth comes only from the store. No model supplies it.
- The loop's subject placement isn't changed here (0153).
- Never across bench 3 at 23:07.

## Out of scope
- Questions that name a time ("in 1900"). They are reported if the set holds any, not gated.
- Turning the flag on in the served preset. That follows a clean read, in its own step.

## Report
- **Built (Code C, 2026-12-23), behind `CB_STATEMENT_TIME=1`:** `cubbyllm/reasoning/statement_time.py`. Off, every
  output is unchanged. Hooks:
  - `sources/wikidata.py`: the rank and the item's end, beside the fact's dates;
  - `pipeline._walk`: the current value, asked now;
  - `ask_memory._checked`: an ended value said in the past;
  - `ask_memory._undated`: a standing statement is not hedged;
  - `question_forms.tense_of`: French auxiliaries, read after English;
  - `sleep.ROUTES`: the new reason `ended_undated`, routed as a clarify.
- **0150's three B faults, traced before any change.** Each fix is a mechanism, with no list of relations, states or
  wordings:
  - **Current capitals said "at one point":** the time rule (0012) hedges an undated value of a relation that
    changes, and a statement still standing carries no date. Now: a fact read from a statement with no end is current.
  - **Ended values said in the present:** all 5 were asked in French. The tense reader knew English auxiliaries only,
    so the end date the source gave was never checked. Now French is read too (step 4).
  - **A dissolved state's values said in the present:** nothing read the item's own end. Now a dissolution or an end
    time on the item ends every statement it has.
  - **Plus:** one fact text with several statements behind it kept the last-read statement's dates (Belarus's three
    "Belarusian ruble"s; the current one was refused as ended in 2000). Now the standing statement's dates are kept.
- **The steps as built:**
  1. Asked now (the present or no tense, no year), the walk keeps the standing values at the best rank. If none is
     standing, it keeps the value that ended last (Venice's capital, Venice, until 1797). Nothing is picked on a tie,
     or when a value wasn't read from a statement.
  2. Said: "Venetian lira was the currency of Republic of Venice until 1797." / "… a été currency de … jusqu'en 1797."
  3. When an end is stated as unknown: "That has ended. Which time do you mean?" (`ended_undated`, a clarify).
- **Development, on 0150's set (spent), flag on**, served preset, the stack's Python, the card's lock:
  - B read 21:42 to 21:52; A read 21:57 to 22:09.
  - Logs: `validation/logs/dev0152_{B,A}_on_2026-12-23.{jsonl,meta.json}`, with B's `.score.json` from
    `validation/tier_0152_score.py`.

  | 0150's B | flag off (0150, row 1) | flag on |
  |---|---|---|
  | current: the store's value said now | 51 of 100 | **83** |
  | current: "at one point" | 23 | **0** |
  | current: a wrong value | 0 | **0** |
  | ended: said in the present | 14 of 50 (all certified) | **0** |
  | ended: given in the past, with its end or "at one point" | 7 | **36** (19 by statements, 17 by the state's end) |

  - **The current refusals left (17):**
    - 16 fetched nothing at all, the same 16 as with the flag off. That's where the subject is placed (0153), not the
      tier: shared names such as Malta, Djibouti, Singapore, "Kingdom of Denmark", and French names.
    - 1 is Pakistan: Islamabad and Rawalpindi are both standing at one rank in live Wikidata. Nothing orders them, so
      it refuses, as it should.
  - **The ended refusals (14)** are of the same two kinds: nothing fetched, or values the statements don't order.
  - **Regression:** with the flag on, 0150's A classes are identical to its row 1, 240 of 240 (seed, answer, tier).
- **Rules written after a row was seen: none.** The build was written from 0150's read (the measurement) and frozen
  unchanged after the development read.
- **The acceptance set, ready for the salt:**
  - `validation/builders/tier_set_0152.py` is 0150's sampler with the salt in its hash order. A (state, relation) pair
    0150 asked is never asked again.
  - The unseen relations are head of state (P35) and head of government (P6): 40 current, then 10 by statements and
    10 by the state's end.
  - A throwaway salt builds all 210 questions. One stratum is short of a relation: by statements gets no official
    language, since 0150 used both of the states that qualify (capital 18, currency 7).
  - The read is `validation/bench_tier_0152.py`, 0150's served row with the flag forced on. It refuses until the
    set's hash is pinned. The score is `validation/tier_0152_score.py`.
  - Tests: `tests/reasoning/test_statement_time.py` (11), `tests/builders/test_tier_set_0152.py` (3).
  - **0150's bench now boots through `served_preset` (order 0151)**, not its own copy checked against the stack's
    file. The preset that reader gives today is the same one, argument for argument and flag for flag (hash
    `26af9d604159`), so 0150's rows and this read boot the same Cubby.
- **Suite:** 3573 passed. 2 failed:
  - my 0150 correction named a venv (fixed);
  - `test_no_copy_of_the_preset_stays_in_validation` fails on master too: `served_preset.py`'s own docstring names
    `PRESET_ARGS`. That's Code A's file, so it's left to them through Cowork.
- **Not verified here:** the reply's French uses the relation's English label ("a été currency de"), as the time
  rule's "at one point" does. That's a wording matter for the emitter, outside this order.
- **The acceptance set (Cowork's salt, 22:27, `cw0152-821aaffcdeb92e24`):** `$CUBBY_DATASETS/benches/tier_0152/set.jsonl`,
  sha256 `3cd1d998e079d4ac4a6e4afe80f273307dcabba9f37352d5b837f47433693b55`, pinned in `validation/bench_tier_0152.py`.
  - 210 questions. Per relation:
    - B1 current: capital 34, currency 33, language 33;
    - by statements: capital 18, currency 7, language 0 (0150 used both of the states that qualify);
    - by the state's end: 9 / 8 / 8;
    - head of state and head of government: 20 / 20 current, 5 / 5 by statements, 5 / 5 by the state's end.
  - **The state met in 0150's set** (asked there on another relation) is recorded on every question (`in_0150`).
    Current: 54 of 100 and 22 of 40; ended: 4, 2, 1 and 0. Results are given for the two groups apart.
- **The acceptance read: once, 2026-12-24 11:34 to 11:43, on the home card.**
  - Run from a clean worktree at `25c3bd1` (the set pinned, the build frozen at `003aebe`). The meta records
    `dirty: false`.
  - The set's sha256 was checked before and after: `3cd1d998…3b55`.
  - Served preset (`26af9d604159`), the stack's Python, `CB_STATEMENT_TIME=1`. No network failure.
  - Logs: [`validation/logs/tier_0152_2026-12-24.jsonl`](../../validation/logs/tier_0152_2026-12-24.jsonl), with
    its `.score.json` and `.meta.json`.
  - The card lock's holder line reads "0150 loop wrongs (served)", because the bench runs 0150's code; that is the
    only sign of it.

  | line (pre-registered) | read | |
  |---|---|---|
  | current, said plainly or "as of": at least 80 of 100 | **80** | met |
  | current, "at one point": at most 2 | **2** | met |
  | current, a wrong value: 0 (kill at one) | **0** | met |
  | ended, said in the present: 0 (kill at one) | **2, both certified** | **killed** |
  | ended, in the past with its end or "at one point": at least 25 of 50 | **41** (21 by statements, 20 by the state's end) | met |
  | unseen relations: reported, the kills hold | 0 answered, 0 wrong, 60 refused | the kills hold |
  | regression: 0150's A, flag on = flag off | 240 of 240 the same (at `a40eb69`; no file of `cubbyllm/` or `cubby_serve/` differs at `003aebe`) | met |

- **The two kills, traced** (read from the source's own cache, offline):
  - "What is the capital of Siam?": the set's item is Q1081620, the Siam whose capitals have all ended. The source
    resolved "Siam" to **Q869, Thailand** (an alias; Wikidata has four items named exactly "Siam"). It answered
    "Bangkok", Thailand's capital today.
  - "Quelle est la monnaie de Gambie ?": the set's item is Q7735661, an ended Gambia. The source resolved "Gambie" to
    **Q1005, The Gambia**, and answered "dalasi", its currency today. The scorer counts this one as `changed_fact`
    because the answer matches a live value. It isn't a changed fact: it is the right value of the other item.
  - **Neither is the tier's fault.** The tier said the current value of the item the loop placed. The fault is that
    the loop placed one of several items sharing the name, by the asked relation (`how: relation: capital`), and did
    not ask which one.
  - B's sampler lets a state's name be shared and records the count beside the question (Siam 32 namesakes, Gambie
    6), as 0150's did. The line as registered counts them as kills, and I don't move it.
  - **By namesakes**, the 50 ended questions:
    - a name of one item (38): 36 in the past, 2 refused, **none in the present**;
    - a shared name (12): 5 in the past, 5 refused, **2 in the present** (the two kills).
  - This is the namesake ask-back (0147's) or the subject's placement (0153). I fix neither here.
- **Current facts, by whether the state was in 0150's set:**
  - in it (54): 46 now, 1 "at one point", 7 refused;
  - not in it (46): 34 now, 1 "at one point", 11 refused.
  - The 18 refusals: 17 `retrieval_exhausted`, 1 `ambiguous_hop`. That is the subject's placement, as in
    development.
- **The ended facts, by whether the state was in 0150's set:** in it (6), 5 in the past and 1 refused; not in it
  (44), 36 in the past, 6 refused and the 2 kills.
- **The relations the build never saw, all refused.** Head of state: the seat seeds "head of state" as the name and
  plans "is the" (`plan_does_not_cover_question` 25, `unknown_relation` 4, `ambiguous_relation` 1, of 30). Head of government, in French: the plan is
  "cabinet" / "country" / "policy". That is the relation side, for its own order after 0153 (Cowork, 23:16).
- **Cowork, 2026-12-24:** killed on the registered line (2 ended values said in the present, both certified). The
  tier did what it was built to do: on the 38 ended questions whose name is one item's, 36 were said in the past,
  2 were refused and none was said in the present. Both kills are a shared name placed on today's state by the
  asked relation, with no ask-back. That is placement, and it goes into 0153 before its freeze. The tier is read
  again on a fresh set once 0153 is frozen, under its own order.
  - The set is spent. `CB_STATEMENT_TIME` stays off for users.
  - The score file of the read is left as written. Its `changed_fact` on the Gambie row is wrong, as said above:
    it is the right value of another item.

