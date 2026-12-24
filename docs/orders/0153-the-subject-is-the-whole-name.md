# 0153 — The subject is the whole name: the host places it, a word of it is never taken alone
status: open; taker: Code C, after 0152; the mechanism and the lines are put to Cowork before it is built
written: 2026-12-23 by Cowork · follows: 0150 (which measured it), 0017, 0147 (which works beside it) · hypothesis: H-E15 (the host places every entity)

## Why
0150 read the served loop once on 240 questions about people's place and date of birth. Each name is the label of
exactly one item in the store.
- **A word of the name is taken as the subject.** On names with an epithet, an ordinal, a particle, a title or a
  short shared surname, the subject was placed on the wrong item 135 times in 200, against 14 in 40 for plain names.
- **Five answers were wrong and certified,** each built on a word of the name: "walker" gave Southgate for someone
  born in St. Louis; "joseph" gave Nazareth for someone born in Toulouse. None in the control. Certified is not correct.
- **The relation is taken as the subject.** "Date of birth" was seeded as the subject on 44 of the 120 date
  questions, and refused.
- **Few are answered at all:** 24 right of 240, and 8 of 40 on plain names.
- Mounting the store changed none of it.

**What it brings:** "Catherine the Great," "Louis XIV" and "Charles de Gaulle" are how people name people. Today a
word of such a name can send the answer to someone else. With the host placing the whole name first, the question is
about the person asked for, or it's asked back.

## Build (Code C)
Mechanisms only. No list of epithets, titles or particles.
1. **The host places the subject before anything is seeded.** It takes the longest span of the question that is an
   item's label or alias in the store's index. The seat's own seed is kept only when it is that span.
2. **A word inside a placed name is never seeded on its own.**
3. **A relation's words are never a subject** ("date of birth," "capital"): the words that bound the relation are
   not offered as a name.
4. **A span that names several items is asked back, as now.** Resolving it belongs to 0147.
5. **Behind one flag, off by default.** The served preset isn't changed by this order.
6. **Development is on 0150's set** (spent as a measurement). Rules written after a row was seen are counted and
   listed.

Before building, Code C writes to Cowork: where the label index comes from when the store isn't mounted, what this
costs a turn, and whether a line below is wrong.

## Acceptance (pre-registered)
A fresh set from 0150's sampler, the same six classes of 40, with a salt Cowork gives after the build is frozen.
0150's items are excluded. It is pinned by hash and read once, with the flag on.
- **A wrong answer certified: 0. Kill: one.**
- **A word of a placed name seeded as the subject: 0 of 240.**
- **A relation's words seeded as the subject: 0 of 240.**
- **The subject placed on the right item:** at least 180 of 240, and no class under 24 of 40.
- **Answered right:** at least 96 of 240.
- **Regression:** 0150's B classes read again with the flag on give the same counts as with it off.

## Constraints
- Truth comes only from the store. No model supplies it.
- 0147 is being built beside this in the claim check (Code A). Its subject guard reads what the loop placed; say in
  the inbox before changing what the loop records about the subject.
- Never across bench 3 at 23:07.

## Out of scope
- Short names that hold several items ("Mozart"): 0147.
- Names that aren't labels or aliases in the store.
- Turning the flag on in the served preset. That follows a clean read, in its own step.

## Report
