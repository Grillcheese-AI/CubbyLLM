# 0173 — Small talk is talk: a greeting or a farewell gets a reply, in the person's language
status: in progress (Code A, 2026-12-28: item 0, the count, done, `11179f6a` on `code-a/0173-smalltalk`, local; next: Cowork rules on the rule and the flag); taker: Code A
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
