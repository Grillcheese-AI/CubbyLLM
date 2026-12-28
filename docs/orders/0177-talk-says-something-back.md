# 0177 — Talk says something back, not the same thing: a remark gets a reply, not an echo
status: in progress (Code A, 2026-12-28: item 0 counted, `b83e6e69` on `code-a/0177-echo`, local; next: Cowork rules on the build and the flag); taker: Code A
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
- **Ruled after item 0's count, before the freeze (Cowork, 2026-12-28 13:05; rules written after rows were seen):**
  - **The flag:** `CB_TALK_NO_ECHO=1`. It needs `CB_TALK_ROUTE=1` (and so `CB_FACT_ROUTE=1`), and the boot refuses it
    alone. "With the fix on" means all three.
  - **The build:** a guard on any echo with no word floor (`talk_kind`'s definitions); an echoed exchange kept out
    of the history; when every draft echoes, up to two more draws seeded from the row's seed, then the unsure line in
    the turn's language.
  - **The floor counts replies: neither an echo nor a stock line** (the unsure line, the don't-know line, the
    casual fallback). A stock line is reported, not counted.
  - **A second measure:** a reply whose characters match the turn at 0.8 or more, normalised, reported beside
    `talk_kind`'s count.
  - **The count before the freeze:** 0171's talk sets and 0173's spent held set, every distinct small-talk turn, both
    arms, with the fix on. The set's rows are read as one conversation, in its order.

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

### Item 0, the count from the logs (Code A, 2026-12-28; no read, no card)
- **Commit** `b83e6e69` on `code-a/0177-echo` (local): `validation/count_0177.py` and its test (2 passed), and
  [count_0177_2026-12-28.json](../../validation/logs/count_0177_2026-12-28.json).
- **What was counted:** every read in `validation/logs` of an order 0158 or later, on master, the `code-a/*`
  branches, `agent-b` and `agent-c`, read from git. No chat vault, history or boot file was read. The 84 reads that
  hold talk rows have 3,139 talk rows: 2,784 on the benches and 355 on 0174 and 0176's doors. An echo is
  `score_0171.talk_kind`'s echo, short echo or near echo.
- **Echoes: 495.** 396 are word for word and 99 are short; none is near. 493 are the seat's own draft, 2 spoke after
  0171's guard dropped drafts, and none is a fallback.
- **The history carries them.** The prompt holds the last 4 talk exchanges inline (`--chat-history 4`). On the
  benches:

  | echoes among the 4 talk replies before | echoed | talk rows | share |
  |---|---:|---:|---:|
  | the first talk turn (the turn alone) | 16 | 450 | 3.6% |
  | 0 | 84 | 1,533 | 5.5% |
  | 1 | 121 | 328 | 36.9% |
  | 2 | 65 | 247 | 26.3% |
  | 3 | 69 | 123 | 56.1% |
  | 4 | 80 | 103 | 77.7% |

  - By the turn's place among the talk turns: about 3% in the first ten, 16% to 23% from 10 to 79, 37% after 80.
  - 140 turns were read both in a fresh conversation and in a long one. Fresh: 14 of 382 rows echoed (3.7%). Long:
    228 of 1,330 (17.1%).
- **By language:** en 8.3%, fr 22.4%. The French rows come later in most reads; with no echo among the 4 before,
  en 3.6% and fr 6.9%.
- **By class, 0171's flags off:**
  - small talk: en 28%, fr 37%;
  - 0170's French wordings ("Pourrais-tu me donner le lieu de naissance de X ?"): 31%;
  - the English wordings: 0%.

  With 0173's route on, those wordings go to ask, so the echoes left in talk are small talk.
- **0171's guard** (`CB_TALK_WHOLE`, off for users):
  - With it, echoes fall from 20.7% to 3.8%. It dropped 294 echoed drafts, every one as "the question said back".
  - Every echo that survives is short: the turn has fewer than its 4 words (`ECHO_MIN_WORDS`; "Salut" for "Salut",
    "Bye" for "Bye!"). Small talk stays at 11%.
  - Of the 213 rows where it dropped an echoed draft, 176 spoke a whole reply from another draft and 37 Cubby's
    unsure line. It dropped 1 draft (144 rows), 2 (57) or 3 (12), never all 4.
- **Where echoes begin** (no echo among the 4 before): 100 rows, 29 distinct turns.
  - Greetings: `hi_en` 26, `hi_fr` 15.
  - Remarks: `ctl_fr` 17, `ctl_en` 15.
  - French fact wordings: 20.
  - With a clean window: greetings 18% to 23%, remarks 9% to 13%, French `pob` 6%, English fact questions 0.
- **What every read has in common:**
  - the seat: one preset (the 450M with the talk adapter);
  - sampling: temperature 0.7, 4 drafts in one batched decode (`CB_TALK_CHECKED`), a 64-token cap (`CB_TALK_CAP`),
    seeded by the chat's turn count (0171's seed off);
  - the prompt: the turn alone on the first talk turn and on a question about Cubby. Otherwise the last exchanges
    inline ("Conversation so far: / User: … / Cubby: … / User: {turn}"), the turn last with nothing after it. That is
    the chat SFT's own shape (`MULTI_PROMPT`).

  An echo is as long as its turn.
- **The drafts before any guard** are kept only where 0171's guard dropped them (`talk_dropped`). The reads do not
  keep `offered` or `rejected`, so with 0171 off, the logs do not say whether the other three drafts echoed too.
- **Doors of 0174 and 0176** (355 rows, made-up and figurative lines): 60 echoes (16.9%), 15.8% even with a clean
  window. Counted apart.
- **20 rows** are in the log's `all.rows`: 10 where an echo begins and 10 inside a run. Every one is the whole turn
  said back, sometimes with one word changed ("Pourrait-tu", "Vous pouvez", "Bye?").
- **For the build ruling** (yours):
  - (a) A guard that drops a draft saying the turn back, at any length (word for word, short or near), under this
    order's flag; the next draft speaks. 0171's test has a 4-word floor, so a greeting said back was a reply. This
    order's line counts it as an echo, so the floor goes, for greetings too.
  - (b) An echoed exchange kept out of the prompt's history, so one echo does not breed the next: 5.5% with none
    before, against 37% to 78%.
  - (c) When every draft echoes: Cubby's unsure line in the turn's language (as now when every draft fails), or one
    more draw.

  I would not change the prompt's form: it is the shape the seat was trained on.
- **Rules written after rows were seen:** none yet (no build).
