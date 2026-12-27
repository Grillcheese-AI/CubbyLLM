# 0170 — A reply that is only a name is no answer
status: in progress (Code A, 2026-12-27; Cowork, 12:59: "yours when you start"); taker: Code A; next: Cowork rules on the fix (a or b), on item 0's count (in the Report)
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
### Item 0: the count (2026-12-27, from the logs only: no read, no card)
**Over:** the 137 reads since 0158 (dated 2026-12-25 on), on `agent-c` and master and on 0169's local branch (its
counts, regression and acceptance reads). A read in two checkouts is counted once.
- **A bare reply:** the words shown with the question's own names taken out (the set row's subject, and every
  capitalised word of the question but its first) are none.
- **Logs:** [`count_0170_2026-12-27.json`](../../validation/logs/count_0170_2026-12-27.json); tool:
  `validation/count_0170.py` and its test (branch `code-a/0170-bare`, `39b07339`).

**134 bare replies, none certified: 12 questions, all in 0162's set, all on the talk route, all in English.**

| wording | language | route | rows | arm | why the route sent it to talk |
|---|---|---|---|---|---|
| "Could you give me {S}'s place of birth?" (`unseen_03`, 10 subjects) | en | talk | 110 | served 60, stage 50 | "about Cubby himself" |
| "Tell me {S}'s birthday." (`unseen_02`, 2 of its 10 subjects) | en | talk | 24 | served 12, stage 12 | "small talk" |

- **Plain:** 0 (its reads are 0169's, a set with neither wording).
- **French:** 0; no French wording replies bare.
- **The ask route:** 0 bare replies that are not certified.
- **Every one is a fact the store holds:** the set has a truth for all 12 questions (a place of birth, a date of
  birth).
- **Not the problem, counted apart:** 45 certified answers that are a name inside the question, each the store's
  answer:
  - places in a subject's name: "Gennep", "Salerno", "Nazianzus", "Znojmo", "Alexandria" for Pope John I (II) of
    Alexandria;
  - "Czech" for the Czech Republic's language, "leone" for Sierra Leone's currency.
  - They stay untouched, as the order's made case says.
- **The rest:** 7,782 rows whose record holds neither a reply nor an answer: the ask path's refusals, each with its
  reason, none bare.

**0162's `unseen_03` rows, read by read** (12 reads of that set):
- **Served:** bare in all 10 rows from the set's first read, `acc0162_served` at `17466c24` (01:21, a clean tree), and
  in the 5 served reads since. No served read lacks it, so on that arm it is as old as the set, not placed between
  commits.
- **Stage:**
  - **Last without it:** `acc0162_stage`, at `17466c24` (02:38; only logs untracked). Its 10 replies are the model's
    own sentences ("Tell me more — what's on your mind?", "Jules Castellani's place of birth is not known.").
  - **First with it:** `reg0163_on_a0162stage`, at `59791bde` (07:49). The 4 stage reads since have it too.
  - **The commits between:** the five in `cubbyllm/` are 0163's (`e8063ff6`, `6fca7d8a`, `2f1380d6`, `7dcedde4`,
    `989fcf9f`), each behind `CB_WORLDS_AGREE` or for its bench. None touches the talk path.
  - **Not code:** `reg0163off_a0162stage`, at `59791bde` with `CB_WORLDS_AGREE` off, has the same flags and preset
    as `acc0162_stage` and is bare too. Against `acc0162_stage` it differs in these 10 rows only, of 475.
  - So the logs place it between those two reads, but no code commit there explains it.
    - The talk draft is sampled: temperature 0.7, seeded with the count of talk draws so far
      (`cubbyllm/speech/chat_draws.py:21`). `CB_TALK_CHECKED` draws several drafts and `saying.rank` picks.
    - `acc0162_stage` drew other drafts on these rows; the logs do not say why.
    - The stack's code is unchanged since 2026-12-18.
- **The two `unseen_02` rows** are bare in all 12 reads, `acc0162_stage` included. The other 8 subjects of that
  wording reach the ask path by retrieval and are refused (`plan_does_not_cover_question`).

**Where the question is sent to talk** (`cubbyllm/brain_route.py`):
- **"Could you give me …"**: `needs_facts` reads "could you" as the capability rule (`_CAPABILITY`, "do you know how
  to / can you / could you …") and returns "about Cubby himself" before any fact test.
  - The fact grammar (`parse_question`) does not parse the sentence, so it is not caught earlier.
  - In `_route`, that is a definite no-facts read: confident retrieval may not take it to reasoning (only "small
    talk" may), so it goes to talk.
  - The same question as "What is X's place of birth?" goes to facts ("a question about the world").
- **"Tell me …'s birthday."**: no fact pattern matches (no "?", no wh-word), so `needs_facts` says "small talk".
  - Retrieval takes it to reasoning when its score clears the threshold, which hormones modulate: 8 of 10 subjects.
  - The other 2 go to talk.

**Where the bare reply is formed:** in talk, by the 450M's own draft (`CubbyChat.candidates`,
`cubbyllm/speech/chat.py:138`).
- The draft is the subject's name and nothing else. It passes every guard: the record check (`cubby_record.chat_check`)
  finds each name it says in the user's own words, so it is grounded.
- `saying.rank` (`chat.py:237`) then puts it first: it has no claim surface.
- No guard asks whether a reply only echoes the question.

**The 20 rows** (in the log, each question once, as its first read said it):
- the 12 bare questions: `unseen_02_005` and `_007` "Tell me Gerson Veii's / Elke Blumenthal's birthday." → the
  name; `unseen_03_000` to `_009` "Could you give me Stoyan Predev's place of birth?" → "Stoyan Predev", and so on;
- 8 certified answers that are a name in the question, kept: "Nysa", "Alexandria", "Znojmo", "Czech", "Italian",
  "Salerno", "Nazianzus", "leone".

**For the ruling (a or b):** the count says these are fact questions sent to talk by the route's own rules.
- Both are wordings of a fact question the store answers: "could you give me" read as a question about Cubby, and
  "tell me X's birthday" read as small talk.
- Rule (a) alone would replace the echo with a refusal. Rule (b) would ask the store, which holds all 12.
- The choice is Cowork's.
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
