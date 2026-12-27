# 0171 — Talk says nothing broken: no placeholder, no echo, and the same question gets the same reply
status: in progress (Code A, 2026-12-27; Cowork, 16:04: "yours"); taker: Code A; next: item 0, the count from the logs (no read, no card), then Cowork rules on each fix
written: 2026-12-27 by Cowork · follows: 0170 (found on the way, its counts and acceptance reads) · hypothesis: none (the talk path's replies)

## Why
0170 fixed the route, so fact questions no longer reach talk by mistake. Its reads found three faults in talk itself,
and talk is the path users' chat takes.
- **A placeholder said to the user:** "[date]," on 12 talk replies, all "Dis-moi la date de naissance de {S}.", with
  `CB_FACT_ROUTE` off (`placeholder_0170_2026-12-27.json`).
- **The question said back:** 2 flag-off talk replies repeat the French question ("Pourrait-tu me donner le lieu de
  naissance de …").
- **A reply that depends on where the row sits:** the talk draft is sampled at temperature 0.7, seeded by the read's
  own draw count. The same question can get another reply in another read, with no code change. That is how 0162's
  bare replies came and went between reads at one commit.
- **Why it matters:** a template slot or an echo is not a reply a person can use, and it shows the machinery. A reply
  that changes with the row's position can't be tested or trusted.
- **What it brings:** talk says something whole or says it isn't sure, and the same question in the same state gets
  the same reply.
- **In plain words:** Cubby never says "[date]," or your own question back to you, and asking the same thing twice
  gets the same answer.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card). Over every read since 0158, plain included, count:
   - talk replies that carry a template slot ("[...]", "{...}", "<...>", "$N" and any other form the code's templates
     use);
   - talk replies that repeat the question (the reply, with punctuation and case set aside, is the question or
     contains it);
   - talk rows that differ between two reads of one set at one commit.
   Give each by arm, wording and language. Say where the slot comes from, where the seed is set, and what it depends
   on. Give 20 rows. Then **Cowork rules on each fix, flag or none,** before any build.
1. **The rules, by the count:**
   - **a. No slot is said.** A talk draft that carries a template slot is not sent. The next candidate that passes is
     said, or the turn's "I'm not sure" line.
   - **b. No echo is said.** A talk draft that repeats the question is not sent, the same way.
   - **c. The seed is the turn's own.** The talk draft is seeded by the question and the session's state, not by
     the read's draw count, so the same question in the same state draws the same reply.
   - a and b change no certified answer. c changes every talk reply. Cowork rules flag or none for each on the
     count (0169's item 3 test).
2. **Made cases first:** a slot caught in each language; an echo caught; a reply that quotes a word of the question
   inside a real sentence, untouched; the same question at two positions in a read, the same reply under c.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a template slot said, one,** on any read with the fix on.
- **Kill: an echo of the question said, one,** on any read with the fix on.
- **Kill: a right answer lost or a new wrong certified, one,** on the regression.
- **The determinism line (c):** the set read twice at one commit, the second time in another row order, gives the
  same talk reply on every row. One row that differs is a miss.
- **The set:** talk turns in the wordings item 0 finds, in both languages, drawn fresh and stratified by wording,
  with the floors set by wording (0169's lesson). Each turn gets a whole reply or the "I'm not sure" line, at least
  the floor.
- **Regression row by row,** on the six sets of 0162 to 0167, as in 0169 and 0170.
- **If it passes:** a flag, if any, stays off for users. Turning it on is Nick's.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where a rule changes users' replies, < 300 lines a file, `__wiring__`, tests
  pin the claim).
- No chat logs of real people are read for the set. Nick's own chat sessions stay out.
- Rules written after a row was seen are counted and listed.
- The branch is local, from agent-c, as for 0169 and 0170. Nothing in master's working tree is touched.

## Out of scope
- What talk says when it says something whole: its quality is the trunk's and the seat's work.
- Routing (0170) and the French date wordings (an order of their own).

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
