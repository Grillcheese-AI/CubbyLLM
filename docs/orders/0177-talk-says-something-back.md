# 0177 — Talk says something back, not the same thing: a remark gets a reply, not an echo
status: proposed (Cowork, 2026-12-28); taker: Code A, after 0173; next: item 0, the count from the logs (no read, no card), then Cowork rules on the build and the flag
written: 2026-12-28 by Cowork · follows: 0173 (its one missed line: talk_ctl_fr) and 0171 (greetings said back) · hypothesis: none yet (the count first)

## Why
- **0173's route works, and the seat parrots.** 0173 sent all 20 French remarks of its held set to talk. The seat
  then said 11 of them back word for word ("J'ai planté des tomates dans la cour." got the same sentence). 0173
  missed its floor on that alone: 8 of 20 against 11.
- **0171 saw it too:** greetings said back ("Bonne nuit" gets "Bonne nuit").
- **Why it matters:** a person who tells Cubby about their day and hears their own sentence back stops talking to it.
- **What it brings:** a remark gets an answer to it, in the person's language.
- **In plain words:** Cubby stops repeating you and starts answering you.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card), over every committed talk row since 0158, held reads
   included:
   - every echo, short echo and near echo (`score_0171.talk_kind`), by language, class, arm, the talk flags
     (0171's on or off), 0173's flags, and the turn's place in the conversation;
   - where the echo is made: the seat's draft, a fallback, or 0171's guard. Where the logs keep the draft before
     any guard, what it was;
   - what each echo has in common: the prompt's form (the turn last, nothing after it), the sampling (temperature,
     seed, the draft's length), the adapter, the turn's length;
   - give 20 rows.
   Then **Cowork rules on the build and the flag** before any build.
1. **The build, by the count,** behind one flag. Off, every reply is byte-identical.
2. **Made cases first:** a French remark, an English remark, a greeting and a thanks, each answered, not said back.

## Acceptance (pre-registered after item 0's ruling; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a fact question sent to talk, one,** on any read with the fix on (0173's two flags and this one).
- **Kill: Cubby's own line in the other language, one.**
- **Kill: a right answer lost or a new wrong certified, one,** on the regression (the eight sets of 0173's).
- **The line, what this order builds:** each small-talk class's replies that are not an echo (word for word, short
  or near), at least the floor. Each floor is 70% of the count's share on the held size, rounded down. It is set
  from 10 distinct turns or more; a smaller class is reported.
- **Reported, not floored:** whole replies in their language beyond not echoing, and what a reply says. That is the
  seat's quality, out of scope (0173's lesson).
- **Regression row by row** on the eight sets.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where a rule changes users' replies, < 300 lines a file, `__wiring__`, tests
  pin the claim).
- The branch is local, from `code-a/0173-smalltalk` at `81927738` (0175's pin and 0173's route), and every read is
  pinned. Nothing in master's working tree is touched.
- No chat logs of real people are read for the set. Nick's own chat sessions stay out.
- No adapter or trunk is trained in this order. Training is Nick's.
- Rules written after a row was seen are counted and listed.

## Out of scope
- Retraining the seat's adapter or the trunk.
- What a reply says beyond not echoing.
- Cubby's own facts ("How old are you?" answered "Six"): order 0178.
- Turning on `CB_TALK_ROUTE`, `CB_FACT_ROUTE`, `CB_TALK_WHOLE`, `CB_TALK_SEED` or any other flag.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
