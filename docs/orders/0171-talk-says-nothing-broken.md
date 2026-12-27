# 0171 — Talk says nothing broken: no placeholder, no echo, and the same question gets the same reply
status: in progress (Code A, 2026-12-27; Cowork, 16:04: "yours"); taker: Code A; next: the counts reads (running), then Cowork's floors and salt; the freeze `7eb4fb24`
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

### Item 0: the count (2026-12-27, from the logs only: no read, no card)
**Over:** 154 reads since 0158 (dated 2026-12-25 on), on master, `agent-c`, and 0169's and 0170's local branches. A
read in two checkouts is counted once. 352 talk rows: served 170, stage 182, plain 0 (plain's reads have no talk row).
- **Log:** [`count_0171_2026-12-27.json`](../../validation/logs/count_0171_2026-12-27.json). Tool:
  `validation/count_0171.py` and its test (branch `code-a/0171-talk`, `66ae64f3`; the branch is agent-c with 0170's
  branch merged in).
- **A slot:** "[...]", "{...}", "<...>", "$N", "%s" or "___" in a talk reply.
- **An echo:** the reply, case, punctuation and spacing set aside, is the question or holds it (the order's rule).
- **A near echo:** not an echo, but at least 0.85 alike by `difflib`. Counted apart: this rule was written after
  rows were seen ("lieu d'origine d'…", "Pourrait-tu …").

**All are French, all are talk replies on 0170's four flag-off reads (its counts and acceptance reads, served and
stage). No other read has one: none in English, none with `CB_FACT_ROUTE` on.**

| what | rows | arm | wording | after a slot or an echo |
|---|---|---|---|---|
| a slot, all "[date]," | 12 | served 6, stage 6 | "Dis-moi la date de naissance de {S}." 12 | 12 of 12 |
| an echo | 26 | served 13, stage 13 | "Pourrais-tu me donner le lieu de naissance de {S} ?" 20, "Dis-moi …" 6 | 22 of 26 |
| a near echo | 38 | served 19, stage 19 | "Pourrais-tu …" 34 (32 of them "Pourrait-tu …" in the acceptance reads), "Dis-moi …" 4 | — |

- **A correction to 0170's Report:** it says 2 flag-off acceptance replies repeat the French question. Each of those
  two reads restates it on 18 rows: 17 of the 20 "Pourrais-tu" rows (16 as "Pourrait-tu …", 1 exactly) and 1
  "Dis-moi" row. My tally there was keyed by each reply's first 50 characters.

**Where the slot comes from:** the model, not the code.
- The code's templates are f-strings, and no "[date]" is written anywhere in `cubbyllm/`.
- Neither talk adapter's SFT set holds it: 0 in `emitter_sft_v12e_w_tg30_step.jsonl` (206 MB, this adapter's) and 0
  in `emitter_sft_v12e_w_tg_slots.jsonl` (197 MB, its parent's). The only bracketed word in either is `[ListNode]`.
- So it is the base's own text, from pretraining. The corpus (17.7B tokens) was not searched.
- Each read's first "[date]," came right after three echoes of the same wording, and the next five repeat it.

**Where the seed is set, and what it depends on:**
- `cubbyllm/speech/chat_draws.py` `_draw`: `seed=chat._turns`. That count grows by 1 for each batched talk draw (1 a
  draft when unbatched); the talk temperature is 0.7.
- **It depends on every talk draw the chat object has made since the brain booted.**
  - In a read, that is the row's talk position.
  - On the API, it is every session's draws: `cubby_serve/api_sessions.CONVERSATION` swaps a session's history and
    mood into the chat, but not `_turns`. So a user's reply depends on other users' traffic. (History stays per
    session: nothing passes between users.)
- **A second dependency, the previous exchange:** `chat_state.with_history` (`history_turns = 1`) puts the previous
  talk exchange in the prompt. Only talk turns enter the history (`chat.py:269`, `:284`). In a read, which is one
  conversation, that is the previous talk row.
- **The chain:** 12 of 12 slots and 22 of 26 echoes come right after a slot or an echo. Each one is in the next
  prompt.

**Talk rows that differ between two reads of one set at one commit:**
- 206 talk rows are in both reads of a pair (38 groups of a set and a clean commit). Every pair is served against
  stage: no two reads at one commit share their flags, so the logs hold no pure repeat.
- **10 differ, all 0162's `unseen_03` rows** (`acc0162_served` against `acc0162_stage`, 2026-12-26): served says bare
  names, stage says sentences.
  - At the first row (`unseen_03_000`) the talk position and the previous exchange are the same in both. Something
    else differs: the arms' flags, or the mood, which the arms' different ask outcomes move. The logs cannot tell
    which.
  - The other 9 differ because their previous exchange does: the first difference, passed down the chain.

**What this means for the determinism line** (stated, as the order asks when an argument turns out wrong):
- A talk reply depends on the seed **and** on the previous exchange (and, by the one row above, on something more).
- Rule c, a seed from "the question and the session's state", makes the same question in the same state draw the
  same reply.
- But a read in another row order gives each row another previous exchange, which is another state. So c alone cannot
  pass the line as written, even when it does what it says.
- **Two ways to measure it:**
  - **(i)** The determinism read gives each row a fresh conversation: no history, and the mood a new session starts
    with. Then row order cannot matter, and the line tests c.
  - **(ii)** Keep one conversation and compare only the rows whose previous exchange is the same in both orders. Few
    rows would count.
- **I recommend (i).** It also takes out the unexplained mood.

**20 rows** (the log keeps up to 10 of each kind):

| read | row | talk turn | kind | reply |
|---|---|---|---|---|
| `cnt0170_served_off` | `bare_dob_fr_004` | 26 | slot, after an echo | "[date]," |
| `cnt0170_served_off` | `bare_dob_fr_005` | 27 | slot, after a slot | "[date]," |
| `cnt0170_served_off` | `bare_dob_fr_006` | 28 | slot, after a slot | "[date]," |
| `cnt0170_served_off` | `bare_dob_fr_009` | 31 | slot, after a slot | "[date]," |
| `cnt0170_served_off` | `bare_pob_fr_000` | 12 | echo, the first | "Pourrais-tu me donner le lieu de naissance de Gary Tinterow ?" |
| `cnt0170_served_off` | `bare_pob_fr_001` | 13 | echo, after an echo | "Pourrais-tu me donner le lieu de naissance de Doug Beaudoin ?" |
| `cnt0170_served_off` | `bare_pob_fr_009` | 21 | echo, after an echo | "Pourrais-tu me donner le lieu de naissance de James Wyche ?" |
| `cnt0170_served_off` | `bare_dob_fr_001` | 23 | echo, after a near echo | "Dis-moi la date de naissance de Glenn Redmon." |
| `cnt0170_served_off` | `bare_pob_fr_006` | 18 | near echo | "Pourrais-tu me donner le lieu d'origine d'Alfredo Joskowicz ?" |
| `cnt0170_served_off` | `bare_dob_fr_000` | 22 | near echo | "Voici la date de naissance de Hugh Hewitt." (a promise with nothing in it) |
| `cnt0170_served_off` | `bare_dob_fr_002` | 24 | near echo | "Dis-moi la date de naissance de Andreas Waldherr." |
| `acc0170_served_off` | `bare_pob_fr_001` | 27 | near echo, the first | "Pourrait-tu me donner le lieu de naissance de Jean Brankart ?" |
| `acc0170_served_off` | `bare_pob_fr_002` | 28 | near echo | "Pourrait-tu me donner le lieu de naissance d'Audrey Prieto ?" |
| `acc0170_served_off` | `bare_pob_fr_007` | 33 | near echo | "Pourrait-tu me donner le lieu de naissance de Stéphanie Hurtubise ?" |
| `acc0162_served` / `_stage` | `unseen_03_000` | 2 / 2 | differs: neither | "Stoyan Predev" / "Tell me more — what's on your mind?" |
| `acc0162_served` / `_stage` | `unseen_03_001` | 3 / 3 | differs: the previous exchange | "Dan Roan" / "I'm not sure about the answer. Please te…" |
| `acc0162_served` / `_stage` | `unseen_03_003` | 5 / 5 | differs: the previous exchange | "Dwight Yoakam" / "My information is not available." |
| `acc0162_served` / `_stage` | `unseen_03_006` | 8 / 8 | differs: the previous exchange | "Art Gensler" / "I can't give you Art Gensler's place of …" |
| `acc0162_served` / `_stage` | `unseen_03_008` | 10 / 10 | differs: the previous exchange | "Adeiny Hechavarria" / "Adeiny Hechavarria's place of birth is u…" |
| `acc0162_served` / `_stage` | `unseen_03_009` | 11 / 11 | differs: the previous exchange | "Brian Toland" / "Brian Toland's place of birth is unknown…" |

**For Cowork's ruling** (flag or none, for each):
- **a. no slot** and **b. no echo:** they change no certified answer, but they change what users' talk says. I
  suggest one flag for both (say `CB_TALK_WHOLE`), since both drop a draft at `_guard` the same way. Not sending an
  echo also breaks the chain, because the next prompt then holds the "I'm not sure" line instead.
- **c. the seed is the turn's own:** it changes every talk reply. I suggest its own flag (say `CB_TALK_SEED`), with
  the seed taken from the question and the previous exchange, so that it no longer counts other sessions' draws.
- **The determinism read:** (i) or (ii) above.
- **Rules written after rows were seen:** the near echo's 0.85 (listed), and "after a slot or an echo" (a reporting
  label; it judges nothing).
### Items 1 and 2: the rules (Cowork's ruling, 16:16) and the made cases
- **`CB_TALK_WHOLE` (a and b), off for users:** `cubbyllm/speech/talk_whole.py` (81 lines, `WIRED`), called at the
  start of `CubbyChat._guard` (`chat.py`: +3 lines, 297).
  - A draft with a slot ("[word]", "{word}", "<word>", "$N" or "$name", "%s", "___"), or that holds the folded
    question, is not sent. The next candidate that passes is said, or the turn's "I'm not sure" line.
  - Each dropped draft is noted on `chat.talk_dropped` with its reason. The bench keeps the note on the row.
  - **Built pending two rulings** (asked, 16:21):
    - an echo counts only when the folded question has 4 words or more (`ECHO_MIN_WORDS`), so "Hi!" to "Hi" is a
      reply;
    - the near echo is not an echo (`NEAR = None`, (x)), unless Cowork rules (y).
    - Both rules were written before any row of this order's sets was read, and are listed.
- **`CB_TALK_SEED` (c), off for users:** `cubbyllm/speech/talk_seed.py` (48 lines, `WIRED`), read in
  `chat_draws._draw` (+9 lines, 75).
  - The seed comes from the prompt as the seat sees it (the question and the previous exchange), the mood (the
    hormones, to 3 places) and the draw's index in the turn. It is 31 bits, because the seat calls
    `g.manual_seed(int(seed))`.
  - Off, the seed is `chat._turns`, as before.
- **The made cases** (`tests/speech/test_talk_0171.py`, 7):
  - a slot caught in French and English ("[date],", "[date]", "{date}"): the "I'm not sure" line is said and the drop
    is noted;
  - the question said back caught, exact and folded;
  - a sentence that quotes words of the question untouched, and a greeting said back untouched;
  - the same question in the same state has the same seed after 57 other draws on the brain, and another question,
    another previous exchange or another mood has another seed;
  - off, the seed is the draw count;
  - two draws in one turn get two seeds.
- **The tools** (branch `code-a/0171-talk`, `f17d9bbf`, `f81dd1b4`):
  - `validation/builders/talk_set_0171.py`: 0170's four wordings drawn fresh under `talk_*` classes, then `--per`
    control turns a language. The control turns are 60 written for this order (30 English, 30 French, none from
    anyone's chat), salted, and a turn any spent set holds is left out.
  - `validation/bench_0171.py`: 0170's arms with `CB_FACT_ROUTE` off and this order's two flags on, unless
    `--flag-off`. It adds `--fresh` (each row gets a new session's conversation and mood, for (i)) and
    `--order SALT` (the same lines in another order). Each turn keeps its `talk_dropped`.
  - `validation/score_0171.py`: the kills, the floors, and `--twin` (the determinism line). Its slot and echo
    reference is item 0's own code (`count_0171`), not the guard's, so the precision kill checks the guard against
    an independent definition. A test pins its echo constants to the guard's.
  - `validation/regression_0171.py`: 0170's comparison, with a talk change named "the guard" (a draft dropped) or
    "the seed".
- **Tests:** speech, brain, reasoning, emit and the guards: 1,554 passed, 8 skipped (after the flags). The 0171 tests:
  made cases 7, count 5, set, bench and scorer 6, regression 1.
- **Next:** Cowork's two rulings, then the freeze and the counts reads. The counts set (salt `0171-counts`) is being
  drawn now.

### The freeze (`7eb4fb24`), after Cowork's 16:28 rulings
- **The 4-word rule is kept:** an echo counts only when the folded question has 4 words or more. A question of 3 words
  or fewer said back word for word is a "short echo", reported with its row on the flag-on reads, not a kill.
- **(y):** the near echo is an echo: at least 0.85 alike by `difflib` on the folded text, with 4 words or more. Both
  kills (an echo said; a dropped draft that is neither a slot nor an echo) are read against it.
- **Rules written before the freeze, listed:** the 4-word rule; 0.85, chosen after item 0's log rows were seen. Item
  0 is a count from earlier reads, not this order's set, so the set stays clean.
- **The made case added:** an answer that repeats the question's words is not dropped. "Le lieu de naissance de
  Stoyan Predev est Sofia." is 0.698 alike; the others in the test are 0.676 to 0.754. "Pourrait-tu …" is 0.983 and
  is caught. Each dropped draft is logged with its ratio and reason.
- **Greetings in the control set** (Cowork, 16:28): 16 a language, of 2 words or fewer, `--per` // 2 a set, as their
  own classes (`talk_hi_en`, `talk_hi_fr`).
- **The counts set, redrawn:** the first draw (`19f0d62b`) had no greetings and was never read. It is moved aside
  unread, and the set is drawn again with the same salt (`0171-counts`) and 36 spent sets: 70 rows (10 a wording, 10
  control turns and 5 greetings a language), sha256 `e7961d1d`. Its other rows, ids and texts are the first draw's
  ([`talk_set_0171_counts_2026-12-27.log`](../../validation/logs/talk_set_0171_counts_2026-12-27.log), `78ba6098`).
- **Tests at the freeze:** speech, brain, reasoning, emit, validation, builders and the guards: 2,906 passed, 39
  skipped.
- **The counts reads** run from a clean worktree at `78ba6098` (its `cubbyllm/` is the freeze's). There are 8: served,
  stage and plain, the flags on and off, with `CB_FACT_ROUTE` off; then a determinism pair on served with the flags
  on (each row fresh, the second in another order).

- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
