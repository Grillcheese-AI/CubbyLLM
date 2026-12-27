# 0170 — A reply that is only a name is no answer
status: in progress (Code A, 2026-12-27; Cowork, 12:59: "yours when you start"); taker: Code A; next: item 0, the count from the logs (no read, no card), then Cowork rules on the fix
written: 2026-12-27 by Cowork · follows: 0169 (found on the way, its regression) and 0166 (its 12 chat turns, listed out of scope) · hypothesis: none (the chat path's replies)

## Why
Two reads found Cubby replying to a question with nothing but the person's name.
- **0169's regression:** the 10 rows of 0162's `unseen_03` class ("Could you give me X's place of birth?") are
  answered on the chat path with the bare subject name, nothing certified. The change is older than 0169: 0164's
  regression read at `6d45425f` already has it (`reg0164off_a0162stage_2026-12-26.jsonl`).
- **0166:** 12 chat turns were routed to talk, and their reply was the bare name. They were listed out of scope
  there, as routing.
- **Why it matters:** a reply that only repeats the name reads like an answer and gives none. It is neither the
  store's answer, certified, nor an honest "I can't answer that". SERA says what it holds or says why it can't.
- **What it brings:** every question gets an answer from the store or a plain refusal, never an echo.
- **In plain words:** ask Cubby where someone was born, and you get the place or "I don't know", not the name back.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card). Over every read on `agent-c` and master since 0158:
   - each reply whose words, with the question's own names taken out, are empty or only punctuation (a "bare
     reply"), by arm (plain included), by wording, by language, and by route (talk or ask);
   - for 0162's `unseen_03` rows, the first read where the bare reply appears and the last where it doesn't, with
     their commits, so the change is placed between two commits;
   - where in the code the question is sent to talk, and where the bare reply is formed;
   - 20 rows.
   Then **Cowork rules on the fix**, before any build.
1. **The rule, one of two, by the count:**
   - **a. The reply's words only:** a bare reply is not sent. The turn's refusal is said in its place, in the
     question's language (0166's reader when `CB_REPLY_LANG` is on, English otherwise). It changes no answer, so it
     may go in without a flag (0169's item 3 test).
   - **b. The route:** if the count shows these are fact questions sent to talk by mistake, they go to the ask path.
     That can change which answer is chosen, so it goes behind one new flag, off for users.
2. **Made cases first:** a bare reply caught in each language; a reply that names the subject inside a real
   sentence, untouched; a certified answer that is itself a name (for example a spouse), untouched.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a bare reply on the set, one,** on any read with the fix on.
- **Kill: a wrong answer certified, one.**
- **Kill: a right answer lost, one,** on the regression.
- **The set:** fresh subjects, in the wordings item 0 finds that reply bare, in both languages, in the arms where
  they do. Each row is answered right from the store or refused, at least the floor.
  - The draw is stratified by wording, and the floors are set by wording (0169's lesson: a floor set on one mix
    and read on another).
- **Regression row by row,** against the latest read of each set before this order: no right answer lost, no new
  wrong, every change listed by cause.
- **If it passes:** a flag, if any, stays off for users. Turning it on is Nick's.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where the rule changes a choice, < 300 lines a file, `__wiring__`, tests pin
  the claim).
- Truth comes only from the store. A refusal is never counted wrong.
- Rules written after a row was seen are counted and listed.
- The branch is local, from agent-c, as for 0165 and 0169. Nothing in master's working tree is touched (the
  0141/0142 files stay as they are).

## Out of scope
- Answering more place questions than today (that is a coverage order).
- The French date wordings 0169 found ("Quelle était / est la date de naissance / décès de …"): an order of their
  own.
- Any change to the served preset or to which flags users have.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
