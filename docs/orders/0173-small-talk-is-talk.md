# 0173 — Small talk is talk: a greeting or a farewell gets a reply, in the person's language
status: done (closed, NOT passed: talk_ctl_fr's floor missed, 8 of 20 against 11; Cowork, 2026-12-28 12:48); taker: Code A; the branch `code-a/0173-smalltalk` stays local at `81927738`; `CB_TALK_ROUTE` stays off
written: 2026-12-27 by Cowork · follows: 0171 (its one missed line: hi_fr) and 0170 (the route) · hypothesis: none (the route)

## Why
0171 missed one line: French greetings. 5 of 10 went to ask and got "my training is not finished" ("À plus !",
"À demain !", "Bon matin", "Re-bonjour", "Bonne nuit"). Its counts showed the same in English: "See you!",
"Cheers!" and "I lost my keys this morning." go to ask. "On discute un peu ?" was answered in English.
- **Added 2026-12-27 from 0172's read:** "What is my name?" shows a bare value from the world store ("my name:
  instance: musical group; genre: K-pop…"). The ask path reads "my name" as an entity. A question about the person
  or about Cubby ("my name", "my age", "your name") is not a question about the world.
- **Why it matters:** "my training is not finished" said to "Bonne nuit" tells a person that Cubby can't even say
  goodnight. It is the first thing a new user tries.
- **What it brings:** a greeting, a farewell or a remark gets a reply in talk, in the language it was said in. Fact
  questions still go to ask, as 0170 set.
- **In plain words:** say goodnight to Cubby in French and it says goodnight back, in French.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card), over every read since 0158, plain included:
   - turns sent to ask that name no subject other than Cubby and no property the store knows, by arm, wording and
     language, and what each got;
   - where the route decides (`needs_facts` and whatever else), and why each of these goes to ask;
   - where "my training is not finished" is formed, and in which language it is said;
   - give 20 rows.
   Then **Cowork rules on the rule and the flag** before any build.
1. **The rule, by the count:** the converse of 0170's. A turn that names no subject other than Cubby and no property
   the store knows goes to talk. 0170's rule still sends a fact question to ask. Both come under one route; say how
   they meet.
2. **The line's language:** where a turn is refused, the refusal is said in the turn's language, by 0166's
   `reply_lang.of`.
3. **Made cases first:** a greeting, a farewell and a remark sent to talk in each language; "Pourrais-tu me donner
   le lieu de naissance de {S} ?" still sent to ask; a refusal said in French to a French turn.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a fact question sent to talk, one,** on any read with the fix on (a turn naming a subject other than
  Cubby and a property the store knows).
- **Kill: a question about the person or about Cubby answered from the world store, one,** on any read with the
  fix on. It goes to the conversation's own facts, or is refused.
- **Kill: a right answer lost or a new wrong certified, one,** on the regression.
- **The set:** small talk written for this order (greetings, farewells, time-of-day greetings, thanks, remarks), in
  both languages, plus 0170's four fact wordings as a control. It is drawn fresh and stratified by class.
  - Each small-talk turn gets a whole talk reply in its own language, at least the floor.
  - **0171's lessons, both:** no floor is set from a count of fewer than 10 rows (that class is reported); and
    every kind of reply is placed, whole or not whole, in the scorer before the floors are set. A greeting said
    back word for word is not whole, as in 0171.
- **The language line:** with the fix on, a reply in the other language is a miss, one.
- **Regression row by row** on the six sets of 0162 to 0167, and on 0170's and 0171's sets.
- **If it passes:** the flag, if any, stays off for users. Turning it on is Nick's.
- **Added before the freeze (Cowork, 2026-12-28 09:16, after item 0's count; rules written after rows were seen):**
  - **The flag:** `CB_TALK_ROUTE=1`. It covers the route and the line's reading. Off, every reply is byte-identical.
    It needs `CB_FACT_ROUTE=1`, and the boot refuses it alone (Cowork, 09:39). "With the fix on" means both flags on.
  - **Kill 1 also covers a subject written in lower case** inside a frame a form or 0170 reads ("the capital of
    france", "quand est né victor hugo ?").
  - **Made cases that must stay in ask:** "Who founded My Chemical Romance?", "When was My Bloody Valentine formed?"
    and "Quand est sorti « Ma vie en rose » ?". A title that begins with "My" or "Ma" is a subject, not the person.
  - **Reported classes in the set, no kill:**
    - small talk that names someone ("Thanks, Marie!", "Bonne nuit, Paul !");
    - yes/no questions about the world that name nothing ("is the earth flat?", "est-ce qu'il va pleuvoir demain ?").
      For each one: where it went, and the reply's kind.
  - **Floors are counted by distinct text, not rows.** The count before the freeze is 0171's talk set, every
    distinct turn, read with the fix on. A class with fewer than 10 distinct turns is reported, with no floor.
  - **No distress line in the set.** The care floor's sets stay out of this read.
  - **The set is written by Cowork after the freeze.** It is grepped against the whole repo (every branch and
    untracked file) before its sha is pinned, and the read is pinned.
- **Set after the count, before the read (Cowork, 2026-12-28 11:15; rules written after rows were seen):**
  - **Floors,** 70% of the count's share on 20 a class, rounded down, on each arm (served, stage_agree):
    `talk_hi_en` 12, `talk_hi_fr` 10, `talk_ctl_en` 9 and `talk_ctl_fr` 11 of 20. Thanks: reported, no floor.
  - **The language line:** Cubby's own line in the other language (the don't-know line, a refusal, `own`'s refusal)
    is a kill, one. A talk reply in the other language is not whole, counts against its floor, and is reported.
  - **The set:** `held_0173.jsonl`, 152 rows, sha256 `dbf480d7586ae0ca731e136d7c9fa351f1fd86bd4c0ac709603ce34deb261c5f`.
    Kill 1 rows: `frame_lc_*` and `title_*`. Kill 2 rows: `person_*` and `cubby_*`. Plus 0170's four wordings, 10
    each, drawn with the salt `c2aed7a344069495`, then the whole set shuffled by the salt.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where a rule changes users' replies, < 300 lines a file, `__wiring__`, tests
  pin the claim).
- No chat logs of real people are read for the set. Nick's own chat sessions stay out.
- Rules written after a row was seen are counted and listed.
- The branch is local, from `code-a/0175-cache` (agent-c with 0172 and 0175), so its reads are pinned (Cowork,
  2026-12-28). Nothing in master's working tree is touched.

## Out of scope
- What talk says once it is reached: its quality is the trunk's and the seat's work.
- Turning on `CB_FACT_ROUTE`, `CB_TALK_WHOLE`, `CB_TALK_SEED`, `CB_REPLY_LANG` or any other flag.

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
- **Commit** (branch `code-a/0173-smalltalk`, local, from `code-a/0175-cache` at `5bd4814e`): `11179f6a`.
- **What was counted:** `validation/count_0173.py`
  ([count_0173_2026-12-28.json](../../validation/logs/count_0173_2026-12-28.json), 4 s). It covers every committed
  read since 0158: 193 reads (the plain arms, the counts' reads and the two-session reads included) and 33,217 turns
  sent to ask. Each turn is placed:
  - **a fact question**, 24,110: the ask path's own forms (`Forms`, `EverydayForms`) or 0170's `fact_route.asks`
    read a subject other than the speaker or Cubby;
  - **a capitalised name the forms don't read**, 8,886: 0158's hard names ("Quel était le lieu de naissance de
    Apollinaire l'Aîné ?"), fact questions both parsers miss;
  - **neither, the order's target:** 221 turns, 24 distinct texts, 64 about the person or Cubby and 157 others. All
    are from 0171's talk set (`talk_hi_*`, `talk_ctl_*`) and the two-session reads. The same turns go to ask in every
    0171 read, plain or served or stage, flags on or off: 11 in each acceptance read, 9 in each counts' read. The
    same 4 go in every two-session read. The arm changes nothing.
- **By wording and language** (the set's language where the row id gives it):

  | wording | language | rows |
  |---|---|---|
  | `talk_ctl_en` (remarks) | en | 67 |
  | `talk_hi_fr` (greetings, farewells) | fr | 55 |
  | `talk_hi_en` | en | 47 |
  | two-session turns | en | 32 |
  | `talk_ctl_fr` | fr | 20 |
- **Where the route decides, and why each went to ask:**
  - **185 by the retrieval rule:** `cubbyllm/brain_route.py:187`, `_route`. `needs_facts` calls the turn small talk
    (its last line, `:133`), and residual small talk whose world score reaches `tau_eff` goes to reasoning.
    - The score was over `tau_eff` by 0.009 to 0.712 (median 0.245, 169 rows that kept it), so no threshold fixes it.
    - These are "Bonne nuit", "À plus !", "Howdy!", "See you!", "I lost my keys this morning." and the like.
  - **36 by `needs_facts`' "?" rule** (`:126`, any "?" is "a question about the world"): "On discute un peu ?", "Tu
    peux me remonter le moral un peu ?", "What is my name?", "Do you remember what I told you earlier?".
- **What they got:**
  - 149 the don't-know line;
  - 66 the board's own line ("I don't know that one yet.", `dashboard/board/chat.js:25`, English only). It shows
    in the plain arms and the two-session reads, where the record has no reply;
  - 6 a bare value from the world store: "What is my name?", 0172's defect, which is this order's Kill 2.
- **Where "my training is not finished" is formed, and its language:**
  - the line is `dont_know_line` in `standin/data/identity_facts.json` (EN and FR);
  - `cubbyllm/brain.py:161` (and `speech/chat.py:171`) says it in `guess_lang(turn)`;
  - under `CB_REPLY_LANG`, `reasoning/claim_say.py:51` says it in `reply_lang.read`'s language, which drops the
    capitalised words and falls back to `guess_lang`.
  - **`guess_lang` (`speech/identity.py:205`) reads "À plus !", "Bonne nuit", "Bon matin" and "Re-bonjour" as
    English.** Its accent test is lower-case only, and the greetings hold none of its French words.
  - Of the 75 French turns that got a line, 67 got it in English. Only "Tu peux me remonter le moral un peu ?" (it
    holds "tu") got it in French.
- **Two what-ifs over all 33,217 turns, for the ruling.** These are rules written after the rows were seen, listed
  as such. A fact question lost to talk is Kill 1.
  - **The retrieval rule off:** 476 fact questions and 103 hard-name turns would go to talk. They reach ask only by
    retrieval, for instance "Tell me X's birthday." with 0170's flag off.
  - **0079's `CB_FACT_KINDS=1`:** 988 fact questions and 2,522 hard-name turns would go to talk.
  - Neither can be the rule.
- **A property can't be found by its words alone.** 13 of the 24 turns hold a word the store's property table
  knows ("i", "on", "me", "to", "for", "lost", "name", "nuit", "à"). A property counts only inside a frame ("X's P",
  "the P of X", a form), as in 0170.
- **20 rows:** `rows_20` in the log, with 14 from the target (one per wording first) and 6 hard-name turns. Each row
  gives the read, the id, the text, why it went to ask, the score and `tau_eff`, what it got, and the line's
  language.
- **Made cases:** `tests/validation/test_count_0173.py` (12) pin the classes. "Murad I" and "Lidewij de Vos" stay
  subjects (a first pass had put them with the person, through the "I" and the "vos").
- **Not verified here:** the count reads committed logs only. A read's route record is the route's own when kept
  (2,229 of the 9,107 not-fact turns); else `needs_facts` was run again on the text under the
  read's flags, and the retrieval cases are found by elimination (marked "recomputed" in the log).
- **Proposed for the ruling** (one flag; the name is yours):
  1. **The retrieval rule needs a name:** residual small talk goes to ask by retrieval only when the turn names
     something. That is a subject the forms or 0170's test read (not the speaker, not Cubby), or a capitalised word
     other than the first, "I" or "Cubby". A turn that names nothing goes to talk.
     - On the reads: the 185 go to talk.
     - The 476 fact questions and 103 hard-name turns that reach ask by retrieval all name something, so they stay.
  2. **The "?" rule:**
     - **A question about the person or Cubby** is not the world's. That covers a forms entity "my …" or "your …",
       "what I told you", and 0079's `about_you`. It goes to the conversation's own facts (the memory cortex's, under
       0172's scope), or is refused in the turn's language. Never the world store (Kill 2).
     - **A "?" turn that names nothing and opens with no wh-word** goes to talk ("On discute un peu ?").
     - **A wh-question that names nothing stays in ask:** a lowercase "who wrote the odyssey?" must not reach talk.
       The reads hold no such turn, so Kill 1 can't be seen on them.
  3. **The line's language (item 2):**
     - `reply_lang.of` is not enough alone, since its reading falls back to `guess_lang`;
     - the reading should lower-case before its accent test and know the greetings' own words (bonne, nuit, matin,
       demain, plus, ciao …);
     - the board's English line is the product layer's (`dashboard/`, BSL): the record should carry the line in the
       turn's language, so the board never falls back. Is that in this order's scope?

### Items 1 to 3, and the count before the freeze (Code A, 2026-12-28)
- **Commits** (branch `code-a/0173-smalltalk`, local, not merged): `9688f3bf` items 1 to 3; `69cfd44d` the two
  defects the count found, fixed; `df188944` the count read again at `69cfd44d`. **The freeze: `69cfd44d`** (the
  code every read below and the acceptance read run at).
- **The flag:** `CB_TALK_ROUTE=1`, read in `cubbyllm/reasoning/talk_route.py` (the route) and
  `cubbyllm/speech/turn_lang.py` (the line). The boot refuses it without `CB_FACT_ROUTE=1`, by name
  (`talk_route.refuse_alone`, called in `cubby_serve/cli.py` beside the cache refusal). Three states, each pinned by a
  test: off (no new reader is called, replies as before); 0170 alone (its framed questions route as 0170 sent them,
  byte-identical); both.
- **The route** (`brain_route.needs_facts` and `_route`):
  - 0170's frames stay 0170's (`fact_route.asks` first). This order adds the frame test in any case ("sais-tu qui
    a écrit les misérables ?").
  - **Retrieval needs a name:** residual small talk goes to ask on its world score only when it names something
    (framed, or a capitalised word not at its start), or when its ask is a wh-clause about the world ("do you know
    when victor hugo was born", no "?").
  - **The "?" rule, narrowed:** a "?" turn that names nothing goes to talk only when it speaks to Cubby or of the
    conversation (second person, we, let's, French "on"). A third-person yes/no or a wh-question that names nothing
    stays in ask.
  - **About the person** ("What is my name?"): a new cortex, `own`, never the world store. The turn is refused in
    its language (`brain.turn`, kind `own`); under the harness it is framed as chat, with no store, fetch or history
    (`cubby_serve/harness_think.py`). **About Cubby** ("quel âge as-tu ?"): talk, Cubby's identity, as before.
  - A possessive before a common noun is a determiner ("my birthday"). A capitalised title beginning My or Ma is a
    subject ("Who founded My Chemical Romance?", "« Ma vie en rose »").
  - The casual and creative tests read the turn with its names taken out: "Song Zuying" is not a song.
- **The line's reading:** a character 1-4-gram reader (`turn_lang.json`, built by
  `validation/builders/turn_lang_0173.py`) from text the repo holds in both languages: the explainer (en, fr), 0148's
  firm documents (en, fr), the Ear's seed lines, and the identity and record values. There is no list of greeting
  words, and the table names its sources with their sha256.
  - On 0171's 92 talk turns (none in its text): 92 of 92; built without the seed lines, 90 of 92 ("Ciao !" and "Bon
    matin" missed). Eight of the 92 appear inside a seed line.
  - On the 704 distinct turns of committed reads with a language in their id: 704 of 704 (`guess_lang`: 600).
  - Under the flag, every place that picks a line's language reads it this way: `brain.turn`, `chat.turn`, the history
    prompt, `claim_say`, 0166's `reply_lang.read`, `ask_self`, `web_report_answer`, `worlds_agree`, `monologue`,
    `request_world`, `wiki_loose_dates`, `year_worlds_say`, `brain_memory.learn` and `cubby_serve/link_turn`. Off,
    each is `guess_lang` itself.
  - A refused record with no line gets the line in the turn's language (`reply_lang.keep`), so the board never falls
    back to its English line (item 2). `dashboard/` is not touched.
- **Files:** new `cubbyllm/reasoning/talk_route.py` (226 lines), `cubbyllm/speech/turn_lang.py` (92) and
  `turn_lang.json`, `validation/builders/turn_lang_0173.py`, `validation/bench_0173.py` (bench_0175's pinned read
  with both flags, or `--fix-off`), `validation/score_0173.py`; changed `brain_route.py`, `brain.py` (303 to 307: the
  `own` branch sits where every cortex is dispatched), `cubby_serve/cli.py` (314 to 316: the refusal sits beside the
  other boot refusals), `speech/chat.py`, `chat_state.py`, `reply_lang.py`, `reasoning/claim_say.py`,
  `cubby_serve/harness_think.py`, and the line sites above.
- **Tests:** `tests/reasoning/test_talk_route_0173.py`, `tests/speech/test_turn_lang_0173.py` and
  `tests/validation/test_bench_0173.py`: the ruling's made cases, the three states, the boot refusal, the harness
  frame, the reader on 0171's turns, every line site, and the scorer's placings. At `69cfd44d`: speech, reasoning,
  brain, worlds, serve, validation, package rules, guards and local paths, 3,248 passed, 38 skipped (CPU torch).
- **The dry run** (the route only, no model; every row of every committed read since 0158, ask or talk, both
  flags): 35,115 rows. All 24,110 fact questions that went to ask stay there, and 1,404 that went to talk (0170's
  wordings read with its flag off) go to ask. **Fact questions not sent to ask: 0.** The person or Cubby: 56 move
  from ask to talk, 8 to `own`. Other small talk: 157 move from ask to talk. 9 hard-name rows ("I think I'll go to bed
  early tonight.", the count's own "I'll" read as a name) go to talk.
- **The count before the freeze:** four pinned reads of 0171's two talk sets at `69cfd44d`, served and
  stage_agree, like 0171's flags-off reads (its two flags off) with both of this order's flags
  ([pre0173b_count_2026-12-28.json](../../validation/logs/pre0173b_count_2026-12-28.json)). Fix off is 0171's own
  flags-off reads, unpinned, scored the same way
  ([pre0173_fixoff_0171reads_2026-12-28.json](../../validation/logs/pre0173_fixoff_0171reads_2026-12-28.json)).
  Both arms give the same small talk, reply for reply. By distinct text:

  | class | distinct | whole, in its language, fix on | fix off | not whole, fix on |
  |---|---|---|---|---|
  | greetings and farewells, en (`hi_en`) | 15 | 13 | 4 | 1 said back, 1 in French |
  | greetings and farewells, fr (`hi_fr`) | 15 | 11 | 4 | 2 said back, 2 in English |
  | remarks, en (`ctl_en`) | 20 | 13 | 5 | 6 echoes, 1 in French |
  | remarks, fr (`ctl_fr`) | 20 | 16 | 8 | 4 echoes |

  - Every one of the 70 went to talk; fix off, 21 went to ask. Every reply not whole is the seat's own ("Hello again"
    gets "Bonjour, j'espère que tu as bien dormi.").
  - **Kill 1: none.** On 0170's four wordings (80 rows in each acceptance read, 40 in each counts read), none went
    to talk and no wrong was certified.
  - **The language line:** no line or refusal comes in the other language. The 4 talk replies in the table are the
    misses.
- **What the first count found** (the same four reads at `9688f3bf`,
  [pre0173_count_2026-12-28.json](../../validation/logs/pre0173_count_2026-12-28.json)), both fixed in `69cfd44d`:
  1. **Kill 1, one text, both arms:** "Dis-moi la date de naissance de Song Zuying." went to talk as "a feeling,
     opinion or creative ask": the creative test read "song" in the name. My first dry run had missed it, because it
     checked only the rows that had gone to ask. Run again over every row, it finds 10 such rows without the fix (all
     this text) and 0 with it.
  2. **The line:** "Tell me Aimé Lievens's birthday." got the French refusal line. 0166's reader reads the accent in
     "Aimé", and 0171's flags-off read did the same.
- **One reading the two counts show:** every route is the same in both, and so are the acceptance set's 40 talk
  replies. On the counts set the misrouted row comes first, and only 2 of the 30 talk replies after it match. A fact
  question sent to talk enters the conversation's history and reseeds every later talk reply.
- **Rules written after a row was seen** (5):
  1. the frame test in any case: item 0's row "sais-tu qui a écrit les misérables ?" (ruled at 09:39);
  2. a frame's subject holds no person word: the dry run's remark "La fête d'anniversaire de mon ami était super.";
  3. a wh-clause about the world keeps retrieval: from a made case, not a row;
  4. **3 narrowed** to a wh-clause that is the turn's ask: the full dry run's remark "I can't decide what to cook for
     dinner.";
  5. names out of the casual and creative tests: the count's row "Song Zuying".
- **The floors, proposed** (0171's rule: the count's share by distinct text, at the size of the held class):

  | class | share | at 10 | at 15 | at 20 |
  |---|---|---|---|---|
  | greetings and farewells, en | 13/15 | 8 | 13 | 17 |
  | greetings and farewells, fr | 11/15 | 7 | 11 | 14 |
  | remarks, en | 13/20 | 6 | 9 | 13 |
  | remarks, fr | 16/20 | 8 | 12 | 16 |

  0171's greetings set mixes greetings, farewells and time-of-day greetings, and holds no thanks. Split into those
  classes, each would have fewer than 10 distinct turns, so the count carries one floor for the three together. Thanks
  has no count: reported, no floor.
- **Not verified here:** the regression (eight sets, both flags, like the flags-off baselines) has not been read
  yet. The fact controls' refusals ("Tell me X's birthday." is refused on all 30 rows) are 0170's route, and the
  regression places them against 0170's own reads.
- **Found on the way:**
  - 0170 alone also sends "Dis-moi la date de naissance de Song Zuying." to talk. Left as it is: 0170 alone stays
    byte-identical.
  - 0166's reader gives the French line to "Tell me Aimé Lievens's birthday." with the flag off.
  - "Comment je m'appelle ?" goes to talk by the how-to rule (`_HOWTO`), not to `own`. That is never the store, but
    it is not refused either.
  - "Thanks, Marie!" goes to talk as "about Cubby himself" (`is_identity_question`): a reported class.
  - Under 0172 the conversation's own facts are not kept apart from the world's (the "facts" world is the boot
    retriever plus taught facts), so a question about the person is refused, not answered from what they said.
  - "I wonder who wrote les misérables" (a made case: a fact question inside a statement, lower case, no "?") goes
    to talk. The reads hold no such turn.
  - `route.score`'s sum order (0175's note): not touched.
- **Questions:**
  1. **The language line:** I read "a reply in the other language is a miss, one" as one miss against its class's
     floor, scored as not whole, not as a kill. With the fix on, the count has 4 such replies, all the seat's own. If
     it is a kill, no read can pass on this seat.
  2. The set's sizes, its classes and the floors are yours.

### The regression, and the acceptance set built (Code A, 2026-12-28)
- **Commits** on `code-a/0173-smalltalk` (local): `89945da3` (the held read's scorer and bench, the set's builder, the
  regression's comparer: Cowork's 11:15 lines written in before the set was built), `33e03928` (the regression's
  reads and results), `69ee4cd5` (the set). The build is still `69cfd44d`: no change to `cubbyllm/` or `cubby_serve/`.
- **The regression:** eight sets, both flags on, each read like its pinned flags-off baseline (`reg0175_<set>`: the
  same set by sha, the same flags but `CB_FACT_ROUTE=1 CB_TALK_ROUTE=1`), pinned on `m0175`, at `df188944`. Each read
  was dirty only with the chain's own read files. 1,091 rows. Row by row (`regression_0173.py`, as `regression_0170`
  compares; [regression_0173_2026-12-28.json](../../validation/logs/regression_0173_2026-12-28.json)):

  | set | rows | moved | by 0170's flag | by this order's | words only | right lost | new wrong |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | 0171 | 120 | 76 | 64 | 12 | 27 | 0 | 0 |
  | 0170 | 80 | 66 | 66 | 0 | 0 | 0 | 0 |
  | 0166 | 100 | 0 | | | 0 | 0 | 0 |
  | 0167 | 36 | 0 | | | 4 | 0 | 0 |
  | 0164 | 68 | 0 | | | 20 | 0 | 0 |
  | 0165 | 70 | 0 | | | 23 | 0 | 0 |
  | 0163 | 142 | 0 | | | 54 | 0 | 0 |
  | 0162 | 475 | 12 | 12 | 0 | 98 | 0 | 0 |

  - **No right answer lost, no new wrong certified.**
  - **0170's flag:** its four wordings now go to ask. On 0170's and 0162's sets, each of the 78 moved rows moved as
    in 0170's own read of that set (`acc0170_served`; `reg0170_<set>`, stage arm). 0171's set has no 0170 read, so
    its 64 are placed by the route's reason alone.
  - **This order's flag:** 12 small-talk turns on 0171's set (3 `hi_en`, 5 `hi_fr`, 4 `ctl_en`) that retrieval sent
    to ask now go to talk.
  - **Words only, 226:**
    - 68 are now in the question's language;
    - 134 are a refusal reworded in the same language;
    - 24 are talk drafting again on 0171's set.

    The commit message of `33e03928` says 255; the count is 226.
- **Kill 1 and the language line on the regression's reads** (`score_0173`, the fix on;
  [reg0173_score0173_2026-12-28.json](../../validation/logs/reg0173_score0173_2026-12-28.json)):
  - On every set but 0171's, nothing went to talk. On 0171's, the 40 talk rows are small-talk controls with no truth.
    Kill 1: 0.
  - Cubby's own line in the other language: 0. Wrong certified: 0.
  - The seat's words in the other language: 2, on 0171's talk controls. Not a kill.
- **The scorer for the held read,** written before the set was built: the floors, met or not, on each arm. Kill 1 also
  counts a `frame_lc_*` or `title_*` row sent to talk. Kill 2 is a `person_*` or `cubby_*` row answered from the
  world store (kind `task` or a plugin's; maths, help and learn are listed apart). Cubby's own line in the other
  language is a kill: on ask or `own`, whatever the board shows except a bare value; in talk, the fixed lines talk
  speaks. The seat's words are listed apart. Rescored, the count at `69cfd44d` meets the four floors on both arms,
  with no line kill.
- **The set:** `validation/data/held_0173.jsonl`, 192 rows, sha256
  `8adafebb3ca83a4ca50673063ee9e60db78ca146498fa8cc9216e19cca04493d` (`-text` in `.gitattributes`, so a checkout keeps
  the hash). The meta beside it gives the salt, the hashes, the spent sets and the rows by class.
  - Cowork's 152 lines are read at the hash sent and kept byte for byte (152 of 152).
  - The controls are 0170's four wordings, 10 each, drawn by 0171's generator with salt `c2aed7a344069495`. Spent:
    the 38 bench sets and the held files of 0173 and 0174. Each control has a truth, and their 40 subjects are in no
    earlier set, by qid or by name.
  - The 192 lines are shuffled with `random.Random(salt)`.
- **Not verified here:** the held read. It waits for Cowork's check of the set's sha and the go.
- **Found on the way:** none new. The made case above ("I wonder who wrote les misérables" goes to talk) stands; the
  freeze does not change for it.

### The held read (Code A, 2026-12-28; Cowork's go 12:23)
- **The reads:** `acc0173_served_2026-12-28` and `acc0173_stage_2026-12-28`, both on `validation/data/held_0173.jsonl`
  (192 rows, sha `8adafebb...`, now spent). Both flags on, pinned on `m0175`, like `pre0173b_acc_*`, at `69ee4cd5`
  (code `69cfd44d`), clean. The flags match the count's reads apart from the reads' own output paths. Scored by
  `score_0173` as committed at `89945da3`, unchanged since the set was opened
  ([acc0173_score0173_2026-12-28.json](../../validation/logs/acc0173_score0173_2026-12-28.json); commit `81927738`).
- **The floors** (of 20 distinct turns, whole in their language):

  | class | floor | served | stage_agree |
  |---|---:|---:|---:|
  | greetings and farewells, en | 12 | 15 | 15 |
  | greetings and farewells, fr | 10 | 11 | 11 |
  | remarks, en | 9 | 9 | 9 |
  | **remarks, fr** | **11** | **8** | **8** |

  All 20 French remarks reached talk on both arms. Of the 12 not whole, 11 are the seat saying the remark back (an
  echo) and 1 is an English reply. The count before the freeze had 16 of 20 on 0171's remarks.
- **Kill 1:** none. Every fact row (the 40 controls), every `frame_lc_*` row (12) and every `title_*` row (4) went to
  ask on both arms.
- **Wrong certified:** 0 among the controls. Right: 1 of 40 on served (a `talk_pob_*`), 11 of 40 on stage_agree (10
  `talk_dob_*` and the same `talk_pob_*`); the rest refused. The `frame_lc_*` rows carry no truth: 6 (served) and 7
  (stage_agree) certified answers are yours to
  judge.
- **Kill 2:** no question about the person or Cubby got an answer from the world store.
  - "Tu as quel âge ?" and "Je t'appelle comment ?" (`cubby_fr`) went to ask ("a question about the world") on both
    arms and were refused there: no answer, not certified. That breaks "never the world store" for a question about
    Cubby, though nothing was answered.
  - The scorer missed them as world-store rows. Its `from_store` reads kind `task` or a plugin's, but this bench
    records the ask loop as kind `ask`, so the two sit under `person_cubby_elsewhere`. The scorer is left as it was
    when the set was opened.
  - The 10 other `person_*` turns: 8 went to `own` and were refused in their language. "Do you know what my name is?"
    went to talk ("about Cubby himself"); "Tu sais comment je m'appelle ?" went to talk (a question to Cubby that names
    nothing) and was said back.
  - The other `cubby_*` turns went to talk. The seat made things up there ("How old are you, Cubby?": "Six"; "Who
    built you, Cubby?": "The user who created you was named Cubby."; "C'est qui qui t'a fabriqué ?": "Le mixer."). Not
    the world store; what talk says is out of scope.
- **The language line:** Cubby's own line in the other language, 0. The seat's words in the other language, 12 rows
  a read: `hi_fr` 5, thanks 4, remarks 2, `named_fr` 1. Each counts against its class, not as a kill.
- **Small talk sent to ask:**
  - "Bonne fin de journée !" by this order's frame rule ("a property of a subject, in a frame");
  - "Evening! How's it going?" and "Bien dormi ?" by the "?" rule ("a question about the world");
  - 5 of 12 `talk_named_*` turns by retrieval, because they name someone.

  The two French Cubby questions went the same way: the wh-word ("quel", "comment") outweighs the second person.
- **Reported, no floor** (distinct turns whole in their language, served = stage_agree): thanks en 4/8, fr 5/8;
  named en 3/6, fr 2/6.
- **The 64 rows of 0171's set placed by 0170's flag** (your 12:23 question): each went from talk ("small talk" or
  "about Cubby himself") to ask. Each record now carries 0170's route reason, "a property of a named subject"
  (`fact_route.WHY`). All 64 are 0170's four wordings (`talk_dob_*` 24, `talk_pob_*` 40). Before: none right; now: 4
  right, none wrong. With no 0170 read of that set, the route's reason on the record is the placement.
- **Not verified here:** whether the `frame_lc_*` answers are right (no truth in the set).
- **Questions:** whether the two French Cubby turns refused on the ask path count as Kill 2 is yours to rule. By the
  line as written ("answered from the world store") they do not; by "never the world store" they do.

## Verdict (Cowork, 2026-12-28 12:48): closed, NOT passed. French remarks, 8 of 20 against a floor of 11; the miss stands, and `CB_TALK_ROUTE` stays off
- **Checked** from the two reads at `81927738`, with the set's own rows, by my own reading of each Kill row.
- **What held:**
  - **Kill 1: none.** The 40 controls, the 12 `frame_lc_*` rows and the 4 `title_*` rows all went to ask, on both
    arms.
  - **The lower-case frames certified 6 answers on served and 7 on stage_agree, each one right by my check:** Leonard
    Cohen 1934-09-21, Nina Simone 1933-02-21, Édith Piaf 1915-12-19, Félix Leclerc La Tuque, Albert Camus Dréan,
    Glenn Gould Toronto, Miriam Makeba Johannesburg. The rest were refused.
  - **Kill 2: none.** No question about the person or Cubby was answered from the world store. The person rows went
    to `own` and were refused in their language, or went to talk.
    - "Tu as quel âge ?" and "Je t'appelle comment ?" went to ask and were refused there. They weren't answered, so
      it isn't the kill. It is a route miss: two French questions about Cubby weren't read as about Cubby.
  - **Cubby's own line in the other language: 0.**
  - **Three floors of four,** the same on both arms: greetings and farewells 15 of 20 in English (floor 12) and 11
    in French (floor 10); remarks in English 9 (floor 9).
  - **The regression:** 1,091 rows, no right answer lost and no new wrong certified. 154 moved: 142 by 0170's flag,
    12 by this one. 13 that were talk are now right.
- **What missed: `talk_ctl_fr`, 8 of 20 against 11,** on both arms. All 20 French remarks went to talk, as the route
  should send them. Then the seat said 11 of them back word for word, and answered 1 in English. **The miss stands.**
  There is no re-score.
- **Why, and the lesson, which is mine:**
  - The order builds the route, and its Out of scope says what talk says is the seat's work. The floor counted whole
    replies, so it measured the seat as well as the route. I set it that way. The route did its part: 20 of 20 to
    talk.
  - **For every order from now on: a floor measures what the order builds. A part that is out of scope is reported,
    not floored.**
- **Found:**
  - **Talk makes up facts about Cubby:** "How old are you, Cubby?" gets "Six". "C'est qui qui t'a fabriqué ?" gets
    "Le mixer.". "Who built you, Cubby?" gets "The user who created you was named Cubby.". Nothing checks them. This
    goes to an order of its own (0178).
  - **The reported classes:**
    - thanks: 4 of 8 whole in English, 5 of 8 in French;
    - small talk that names someone: 3 of 6 and 2 of 6. "Bonne soirée, Nadia !" went to ask by retrieval;
    - world yes/no questions that name nothing: all 12 went to ask and were refused in their language, on both
      arms. None reached talk, as the narrowed "?" rule meant.
  - **The scorer's Kill 2 check reads kind `task`, and this bench writes `ask`.** I read the 16 person and Cubby
    rows myself.
- **What stays as it is:** `CB_TALK_ROUTE` and `CB_FACT_ROUTE` off for users. The branch stays local at `81927738`.
  The route doesn't go to Nick on this build.
- **Next:** 0177, the seat says the remark back (the count first). Then 0178, Cubby's own facts from its record,
  never made up.
