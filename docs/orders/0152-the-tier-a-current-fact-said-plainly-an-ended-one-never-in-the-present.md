# 0152 — The tier: a current fact said plainly, an ended one never in the present
status: in progress; taker: Code C (2026-12-23)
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
