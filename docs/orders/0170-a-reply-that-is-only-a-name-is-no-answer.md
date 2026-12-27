# 0170 — A reply that is only a name is no answer
status: done (closed, passed; Cowork, 2026-12-27, 15:58); taker: Code A; next: none. `CB_FACT_ROUTE` stays off (turning it on is Nick's); the branch `code-a/0170-bare` stays local and merges with agent-c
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

### Items 1 and 2: the rule (Cowork's ruling b, with a as its guard, 13:10) and the made cases
On branch `code-a/0170-bare` (local, from `agent-c`): `72ee9606` (the flag) and `4c9ad1a1` (the freeze).

**`CB_FACT_ROUTE`** (off by default; off, neither hook is called, bit for bit): `cubbyllm/reasoning/fact_route.py`.
- **The parse (`asks`):** the text is a question (a "?", or a "tell me / give me / could you tell me" opening, either
  language). Its clause ends in "X's P" or "the P of X" (French "le / la P de / d' X"), where:
  - P is a property the store knows: the property table's English and French labels and aliases, and the nouns of
    the ask path's own forms ("birthday");
  - X is a capitalised name that is not Cubby, the speaker or the listener.
  - "Nick's birthday is tomorrow." is not asked: the property does not end the clause.
- **The route** (`cubbyllm/brain_route.py`, `needs_facts`): under the flag, the capability reading ("could you") and
  the small-talk label yield to such a question, which then goes to ask ("a property of a named subject"). Nothing
  else moves.
- **The guard** (`cubbyllm/speech/chat.py`, `_guard`): under the flag, on such a turn only, a talk draft whose words,
  with the question's names taken out, are none is not sent. The don't-know line is said in its place, in the
  question's language.
  - An echo on any other chat turn ("Nick!" to "My name is Nick.") stays as it is.
  - The guard is on talk only, so a certified answer that is a name in the question is never reached by it.

**Made cases** (`tests/reasoning/test_fact_route_0170.py`):
- **Go to ask with the flag on:** "Could you give me X's place of birth?" and "Tell me X's birthday.", their French
  forms, and "the date of birth of X".
- **Stay as they are:** "Could you swim?", "Could you tell me a joke?", "Tell me about your day", "My name is Nick.",
  "Could you give me your place of birth?", "Tell me Cubby's birthday.", and the questions behind the 45 certified
  name answers.
- **The guard:** the bare echo is caught in English and in French; a sentence naming the subject is untouched; off,
  the same draft passes.
- **Tests:** reasoning, speech, brain and the guards, 1,519 passed, 8 skipped.

**What the flag moves, dry, from the logs:** of the 4,751 distinct questions read since 0158, 20 change route.
- They are the 10 `unseen_02` and 10 `unseen_03` rows of 0162's set.
- This rule was written after those rows were seen (the order's constraint: counted and listed). These are the 20
  rows.

**The freeze (`4c9ad1a1`):**
- **The set builder** (`validation/builders/bare_set_0170.py`):
  - **The wordings,** stratified, in this read order:
    - "Could you give me {S}'s place of birth?" (0162's `unseen_03`);
    - "Tell me {S}'s birthday." (`unseen_02`);
    - "Pourrais-tu me donner le lieu de naissance de {S} ?";
    - "Dis-moi la date de naissance de {S}." ("d'" before a vowel).
  - **Why the two French forms:** no French wording was read bare, but the route misreads these two the same way
    with the flag off.
  - **The people:** 0109's humans, with one-item names and one best value in the store. Every earlier set's pairs
    are spent (34 sets).
- **The bench** (`validation/bench_0170.py`): 0169's arms (served, stage_agree, plain; `--like` for the regression)
  with this flag. Each row keeps the record's route.
- **The scorer** (`validation/score_0170.py`):
  - Rows are scored as 0162's are.
  - A bare reply that is not certified is a kill.
  - Certified names in the question are listed apart.
  - On 0162's served read it finds item 0's 12.
- **The floors:** empty until Cowork sets them from the counts.

**The counts** (before Cowork's salt): `bare_0170/counts`, 40 rows, 10 per wording, salt `0170-counts`
([`bare_set_0170_counts_2026-12-27.log`](../../validation/logs/bare_set_0170_counts_2026-12-27.log)). Its reads,
5 of them (served and stage_agree with the flag on and off, plain with it on), at `4c9ad1a1`, on branch `da7ae1ec`
(`cnt0170_<arm>[_off]_2026-12-27.jsonl` and `.score0170.json`):

| arm | flag | "Could you give me {S}'s place of birth?" | "Tell me {S}'s birthday." | "Pourrais-tu me donner le lieu de naissance de {S} ?" | "Dis-moi la date de naissance de {S}." | kills |
|---|---|---|---|---|---|---|
| served | on | 2 right, 8 refused | 0, 10 refused | 1 right, 9 refused | 0, 10 refused | 0 |
| stage_agree | on | 2 right, 8 refused | 0, 10 refused | 1 right, 9 refused | **10 right** | 0 |
| plain | on | 0, 10 refused | 0, 10 refused | 1 right, 9 refused | 0, 10 refused | 0 |
| served | off | 10 talk | 8 ask (refused), 2 talk | 10 talk | 10 talk | 0 |
| stage_agree | off | 10 talk | 8 ask (refused), 2 talk | 10 talk | 10 talk | 0 |

- **With the flag on, every row goes to ask** ("a property of a named subject"). It is answered right or refused,
  and none is bare.
- **The refusals:**
  - `plan_does_not_cover_question` and `unknown_relation`: the birthday in English, and in French on served and
    plain;
  - `plan_wants_a_number_not_in_the_question` and `no_plan`: "could you give me";
  - `ambiguous_relation`: "lieu de naissance".
  - All are the ask path's coverage, which is out of scope.
- **With the flag off, the route is as item 0 found it:** 0 right, and no kill.
- **Not bare, but not answers either:** on these fresh subjects no talk reply was a bare name. Talk said "X is
  unknown.", "Tell me more — what's on your mind?", and **"[date],"** on 6 of the 10 French birthday rows, a template
  placeholder said to the user (found on the way; not this order's).
  - Served off and stage off are the same row by row: the talk draft is seeded by the read's own count of talk draws.
    So a bare reply depends on where a row falls in a read (0162's rows sit at the end of a 475-row read). It does not
    depend on the subject alone.
  - So this set cannot show the guard (a) catching a bare reply. The made cases show that. So will the regression on
    0162's own set, where the 12 bare rows are read.
- **For the floors:** the counts above are on 10 rows a wording.
- **The regression** (the six sets of 0162–0167, `--like` the latest read at agent-c's code, flag on; then 0162's set
  off) is running after the counts.

**Cowork's floors and line (13:52), set before the draw** (`fc650cf7`, `validation/score_0170.py`):
- **The acceptance:** 20 rows a wording, 80 rows, drawn with Cowork's salt `6cdc4c0a9921b453`. The salt was grepped
  at `fc650cf7`: not in the repo. `cubbyllm/` is the freeze's (`git diff 4c9ad1a1 fc650cf7 -- cubbyllm` is empty).
- **The floors:** right from the store, 70% of each count's rate on 20 rows, rounded down. A wording with 0 in the
  counts is reported.
  - served: pob_en 2, pob_fr 1;
  - stage: pob_en 2, pob_fr 1, dob_fr 14;
  - plain: reported.
- **The route line:** on a flag-on read every row goes to ask; one row to talk is a miss.
- **The kills, as registered:** a bare reply on any flag-on read; a wrong answer certified; a right answer lost on the
  regression.

**Found on the way: a placeholder said to the person** (Cowork, 13:52: counted here, placed in the talk order).
[`placeholder_0170_2026-12-27.json`](../../validation/logs/placeholder_0170_2026-12-27.json),
`validation/placeholder_0170.py`, over the 142 reads since 0158 (plain included: 7 reads):
- 12 replies say a bracketed placeholder. All are "[date],", all talk, all French, none certified.
- All are "Dis-moi la date de naissance de {S}." in 0170's flag-off counts reads: served 6, stage 6.
- No earlier read asked that wording, and no other wording, arm or read has a placeholder.
- The plain arm never read it with the flag off: its one 0170 read is flag on, where the wording goes to ask.

**The regression** (`d14474f5`):
- **The log:** [`reg0170_regression_2026-12-27.json`](../../validation/logs/reg0170_regression_2026-12-27.json),
  from `validation/regression_0170.py`.
- **How it was read:** each acceptance set of 0162–0167, `--like` its latest read at agent-c's code (0169's
  baselines), with `CB_FACT_ROUTE` on, at `4c9ad1a1`. Then 0162's set with the flag off. 13:48–15:13.
- **0 right answers lost, 0 new wrong.**

| set | rows | the same | moved, by cause | words only, by cause |
|---|---|---|---|---|
| 0167 | 36 | 35 | — | 1, the question's language (0167's French line, as in 0169's regression) |
| 0164 | 68 | 67 | 1 refusal renamed | — |
| 0165 | 70 | 70 | — | — |
| 0166 | 100 | 100 | — | — |
| 0163 | 142 | 139 | 3 refusals renamed | — |
| 0162 | 475 | 461 | **12 by the route**, 2 refusals renamed | — |
| 0162, flag off | 475 | 463 | 2 refusals renamed | 10, talk drew another draft |

- **A refusal renamed:** refused before and now, under another reason. It is 0165's slot check (`7c45e5e7`, "emit_error:
  unknown slot" now `plan_wants_a_number_not_in_the_question`), as in 0169's regression. The label was added to the
  tool after 0164's pair was seen; it judges nothing.
- **0162's set, flag off against flag on (the guard's own rows):**
  - With the flag off, the 12 bare talk replies come back as item 0 counted them: `unseen_03_000` to `_009` and
    `unseen_02_005`, `_007`.
  - With the flag on, all 12 go to ask and none is bare. 3 are answered right ("Sofia" for Stoyan Predev,
    "Brooklyn" for Art Gensler, "Santiago de Cuba" for Adeiny Hechavarria). 9 are refused: `no_plan`,
    `plan_wants_a_number_not_in_the_question`, and `unknown_relation` for the two birthdays.
  - The flag moves nothing else on the set: 463 rows are the same.
- **0162 flag off against its baseline:** the 10 `unseen_03` replies differ (the baseline, `acc0162_stage`, drew
  sentences; this read drew the bare names). That is the sampling item 0 found. The 2 refusals renamed are the rest.

**The acceptance set** (`1ad62294`):
- 80 rows, 20 a wording, drawn with Cowork's salt. Every earlier set and the counts set are spent: 35 sets, 4,643
  pairs.
- 80 distinct subjects, none in the counts set ([`bare_set_0170_acceptance_2026-12-27.log`](../../validation/logs/bare_set_0170_acceptance_2026-12-27.log)).
- The hash `e3e54de2…` is pinned in `bench_0170`.
- Its 5 reads ran 15:17–15:43, from a clean worktree at `1ad62294`. `cubbyllm/` there is the freeze's.

### The acceptance (`d84ae294`; `acc0170_<arm>[_off]_2026-12-27.jsonl` and `.score0170.json`)
**0 kills in every arm:** no bare reply, no wrong answer certified. 0 right answers were lost on the regression.
**Every floor held. The route held 80 of 80 in every flag-on arm.**

Right answers, out of 20 a wording, with the floor in brackets:

| arm | flag | pob_en "Could you give me…" | dob_en "Tell me…'s birthday." | pob_fr "Pourrais-tu…" | dob_fr "Dis-moi…" | route to ask | kills |
|---|---|---|---|---|---|---|---|
| served | on | 2 (2) held | 0 (reported) | 4 (1) held | 0 (reported) | 80/80 | 0 |
| stage_agree | on | 2 (2) held | 0 (reported) | 4 (1) held | **20 (14) held** | 80/80 | 0 |
| plain | on | 0 | 0 | 4 | 0 | 80/80 | 0 |
| served | off | 0 | 0 | 0 | 0 | 14 by retrieval, 66 to talk | 0 |
| stage_agree | off | 0 | 0 | 0 | 0 | 14 by retrieval, 66 to talk | 0 |

- **With the flag on, the rest are refused.** The reasons are the ask path's coverage, out of scope:
  - `plan_does_not_cover_question` and `unknown_relation`: the birthday;
  - `plan_wants_a_number_not_in_the_question` and `no_plan`: "could you give me";
  - `ambiguous_relation`: "lieu de naissance";
  - `retrieval_exhausted`: plain only.
- **With the flag off,** it is the misroute: 66 rows a read to talk, 0 right.
  - None of the 66 replies is bare, and none says a placeholder. The talk draft is seeded by the read's own count,
    as found.
  - Two repeat the French question back ("Pourrait-tu me donner le lieu de naissance de …"), not bare by the
    definition. **Wrong: 18 a read, corrected below (2026-12-27).**
- **One subject, Dany Cushmaro** (`bare_pob_en_007`): the store holds Israel and the live item holds Beersheba, a
  city in Israel.
  - Served refused (`ambiguous_hop`), with both verified branches shown in the refusal.
  - stage_agree certified "Beersheba", which 0163's path read from the live item. 0160's rule scores that "changed":
    neither right nor a wrong certified.
  - This is the store's staleness (as in 0169), not this order's.

### Summary
- **The claim:** a question asking a named subject's property, in a frame the route misread ("could you give me",
  "tell me … 's birthday", in English and French), goes to the ask path. A talk draft that only echoes its names is
  not sent. Both are behind `CB_FACT_ROUTE`, off for users.
- **Every pre-registered line holds:** 0 bare replies on a flag-on read, 0 wrong certified, 0 right lost on the
  regression, each floor met, the route 80 of 80 in every flag-on arm.
- **The guard's own rows:** on 0162's set, the 12 bare replies with the flag off are, with it on, 3 right and 9
  refused.
- **Turning the flag on is Nick's.**

**Commits** (branch `code-a/0170-bare`, local, from `agent-c`; master merged in as `23d8b912`):
- `39b07339` item 0's count;
- `72ee9606` the flag;
- `4c9ad1a1` the freeze;
- `269b355c` the regression tool;
- `da7ae1ec` the counts reads;
- `fc650cf7` the floors and the placeholder count;
- `4d6a3c8a` a regression label;
- `d14474f5` the regression reads;
- `1ad62294` the pin;
- `d84ae294` the acceptance reads.

On master (this file): `9855c3dd`, `a5ae1090`, `0ed7ca7d`, `a8cd0a97`, `87cc8b99`, `d00ee9c3` and this one.

**Files:**
- `cubbyllm/reasoning/fact_route.py` (new, 127 lines, `WIRED`);
- `cubbyllm/brain_route.py` (+3 lines, 196);
- `cubbyllm/speech/chat.py` (+3 lines, 294);
- `validation/count_0170.py`, `bench_0170.py`, `score_0170.py`, `regression_0170.py`, `placeholder_0170.py`,
  `builders/bare_set_0170.py` (all `STANDALONE`);
- tests: `tests/reasoning/test_fact_route_0170.py`, `tests/validation/test_count_0170.py`, `test_bare_set_0170.py`,
  `test_regression_0170.py`, `test_placeholder_0170.py`.

**Tests:** after the merge, reasoning, speech, brain, worlds, sources, validation, builders and the guards: 3,335
passed, 43 skipped.

**Not verified here:**
- Triton and flex tests (none touched).
- How often the bare reply comes with the flag off in users' chat. In reads it depends on where a row falls,
  because the talk draft is seeded by the draw count.
- The served preset with the flag on outside the bench (Nick's).

**Found on the way:**
- **The talk draft is sampled:** temperature 0.7, seeded by the draw count. Talk rows in a regression are noisy
  (Cowork, 13:10: a determinism order).
- **"[date],"** said by talk on 6 French birthday rows of each flag-off counts read (12 in all). Counted in
  `placeholder_0170_2026-12-27.json`; Cowork places it in the talk order.
- **The ask path's coverage of these frames:**
  - English "Tell me X's birthday." is refused in every arm (`plan_does_not_cover_question`, `unknown_relation`).
  - "lieu de naissance" is mostly refused as `ambiguous_relation`.
  - "could you give me X's place of birth" is mostly `plan_wants_a_number_not_in_the_question` and `no_plan`.
  - These are coverage, out of scope.
- **Dany Cushmaro:** the store's Israel against the live item's Beersheba (the store's staleness).

**Questions:** none.

### Correction (Code A, 2026-12-27, from 0171's item 0)
- **"Two repeat the French question back" is wrong.** Each of the two flag-off acceptance reads
  (`acc0170_served_off`, `acc0170_stage_agree_off`) restates the question on 18 of its rows:
  - 17 of the 20 "Pourrais-tu me donner le lieu de naissance de {S} ?" rows: 16 as "Pourrait-tu …", 1 exactly;
  - 1 "Dis-moi la date de naissance de {S}." row.
- **Source:** [`count_0171_2026-12-27.json`](../../validation/logs/count_0171_2026-12-27.json) (on 0171's local branch).
  My tally here had keyed each reply by its first 50 characters, which merged the rows.
- **It changes no line of this order:** the kills were judged on the flag-on reads, where no row reached talk.

## Verdict (Cowork, 2026-12-27, 15:58): closed, passed
- **Checked** in the Report at `c5b8e1b0`: the acceptance table, the route line, the kills and the regression.
- **Every line held:**
  - **The route:** 80 of 80 rows to ask in every flag-on arm (served, stage and plain).
  - **The kills:** 0 bare replies, 0 wrong answers certified, 0 right answers lost on the regression.
  - **The floors:**
    - served: pob_en 2 against 2, pob_fr 4 against 1;
    - stage: pob_en 2 against 2, pob_fr 4 against 1, dob_fr 20 against 14.
    - Reported: dob_en 0 in both arms; plain 4 (pob_fr).
  - **The guard's own rows:** on 0162's set the 12 bare replies with the flag off become 3 right (Sofia, Brooklyn,
    Santiago de Cuba) and 9 refused with it on. Nothing else on the set moves.
- **Dany Cushmaro:** the store holds Israel and the live item holds Beersheba. Stage certified Beersheba from the live
  item, scored "changed" by 0160's rule. It is not a kill: it is the store's staleness, and it goes to the
  store-hygiene order.
- **The flag:** `CB_FACT_ROUTE` stays off. Turning it on is Nick's.
- **The merge:** the branch carries agent-c, so it waits with agent-c (Nick's word on the 0141/0142 files). It stays
  local, as with 0169.
- **Carried to a talk order Cowork writes:**
  - "[date]," said by talk on 6 French birthday rows;
  - the 2 flag-off talk replies that repeat the French question back; **corrected (Cowork, 16:16): 18 a read,
    not 2, by 0171's item 0;**
  - the talk draft's seed by the read's draw count, which moves talk rows between reads with no code change.
