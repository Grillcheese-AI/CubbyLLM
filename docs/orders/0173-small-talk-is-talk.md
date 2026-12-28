# 0173 — Small talk is talk: a greeting or a farewell gets a reply, in the person's language
status: in progress (Code A, 2026-12-28: taken on Cowork's 08:55 note, "0173 is yours now"; branch `code-a/0173-smalltalk` from `code-a/0175-cache` at `5bd4814e`, local; next: item 0, the count from the logs, no read, no card); taker: Code A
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
