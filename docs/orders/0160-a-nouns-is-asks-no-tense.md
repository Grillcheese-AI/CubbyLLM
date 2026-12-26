# 0160 — An event named as a noun asks no tense, under any of its names; and the wordings 0159 left refused
status: read, not passed, no kill (Verdict 2026-12-25, 20:12); taker: Code C; frozen at `79d56548`, the set of 375 pinned at `f7a2ad71` and spent; the flag stays off; the fixes go to 0162
written: 2026-12-25 by Cowork · follows: 0159 (passed), 0155 · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0159 passed on a fresh 320, and its 80 unseen wordings were all refused. Three of the causes are the host's own,
and one of them refuses right answers in the served preset today.
- **A birthday question is refused with no flag on, with the answer in hand.** Code C's probe of 40 spent turns on
  the served preset (`probe0159_noun_2026-12-25`, clean at `4d2d0658`, no flag; Cowork read the rows):

  | wording | reached the time check | outcome |
  |---|---|---|
  | "What is X's birthday?" | 10 of 10 | refused `time_mismatch`, 10 of 10 |
  | "When is X's birthday?" | 10 of 10 | refused `time_mismatch`, 10 of 10 |
  | "What is the birthplace of X?" | 1 of 10 | 1 `time_mismatch`; 9 stopped before it, at the seat or the walk |
  | "What is X's date of birth?" | 0 of 10 | 9 stopped at the seat's plan, 1 `unknown_relation` |

  On the 20 birthday turns the loop held the date. It is the store's on 18; the other 2 have no one value in the
  store and were not judged (Code C's note).
- **With the stage, "What is the birthplace of X?" is refused 10 of 10** (0159's unseen class). The relation's
  placement put "the birthplace" on P19, and the time check then read "is" as the present.
- **The check's own rule already says what should happen.** "What is the date of birth of X?" names the event as
  a noun, and its "is" is the noun's: no tense is asked (`noun_tense`, 2026-10-24). But the rule reads one name of
  the relation, its label, in one shape, "the … of". 0159's rule b did the same for French with the property
  table's names. On a made fact the check refuses "What is X's birthplace?", "the birth place of", "the birth date
  of", "X's date of birth" and "the deathplace of" (Code C's count, `shape_counts_0159_2026-12-25.json`).
- **The two birthday forms are filed under the present**, beside "Where is X born?". The first two name a noun.
  The third puts the event's own verb in the present, and Nick's rule of 2026-10-24 refuses it. The table files
  them alike.
- **"Où est décédé(e) X ?" was refused 10 of 10** (`entity_unresolved`). The profile question's "Où est X ?" shape
  took "décédé X" as the entity. Its guard is a list of two participles, "né" and "mort".
- **Six more everyday wordings stop at the seat** (60 turns of the 80): it writes no plan the walk can use. The
  placement took the person's name on all 60. Those wordings are spent now, so writing forms for them is no longer
  fitting to an unread set.
- **What it brings:** Cubby answers "When is Victor Hugo's birthday?" with the date it holds, and still refuses
  "Where is Victor Hugo born?". A conventional model answers both and checks the time of neither.

## Build (Code C)
1. **First the counts, written here before anything is built.** Offline, on the nine spent sets (0150's to 0159's)
   and the tables, with the tree as frozen in 0159:
   a. **the names:** for each of the four event relations, the property table's label and aliases in English and
      in French. Which everyday nouns are there ("birthplace", "birth date", "birthday", "ville natale", "date de
      décès"), and which are not;
   b. **the shapes:** every question of the sets and of 0159's probe that names an event relation as a noun, by
      shape ("the N of X", "X's N", "le / la N de X"), with the tense the check gives today and what the turn did;
   c. **the forms:** every form on an event relation filed under the present or the future, by whether its wording
      is a noun's ("X's birthday") or the event's own verb ("Where is X born?"). Code C found 10 such forms and 2
      nouns among them; confirm it on all the tables, hdc's too;
   d. **what must stay refused:** the present and future verb forms of (c). List them. They are the kill class;
   e. **the profile question:** every shape of `ask_forms.profile_ask` that takes an entity after a verb, in both
      languages, and each guard that is a list of words. On the sets: the turns where the entity is not a placed
      name's span, and the turns a rule "the entity is a placed span, or the shape doesn't take the question"
      would change. **A right answer lost: the rule is not built**, and the count comes back to Cowork;
   f. **the six wordings the seat stops**, and "Où est décédé(e) X ?": for each, whether one form per gender takes
      it, and what else that form would take on the sets (a form must not take a question it reads wrong).
2. **The fix is ruled after the counts.** What Cowork expects to rule, none of it built yet:
   - **the noun rule by the table's names**, in the shapes "the N of" and "X's N", as rule b does for "le / la N
     de". The names come from the property table. No name is written in the code;
   - **the two birthday forms filed as a noun's**, so their "is" asks no tense. A change to the table, listed;
   - **the profile question's entity is a placed name's span**, in place of the list of participles;
   - **forms for the wordings of (f)**, each listed in the Report.
3. **One new flag, `CB_EVENT_WORDINGS`, off by default.** The always-on check and the forms table change only
   under it. With it off, every answer and every refusal is as today. The profile rule needs the placement, so it
   runs under this flag and `CB_PLACE_SUBJECT` together.
4. **A fresh set, built once after the freeze with Cowork's salt, read in two arms:**
   - **the served preset with `CB_EVENT_WORDINGS` alone:** what a user of today's Cubby would gain;
   - **0155's stage with it:** the three flags and this one.
   - People under the one-item rule; the spent pairs are left out. Its classes and floors are written here from the
     counts, before the freeze. Cowork writes a new unseen class after the freeze, as in 0159.
5. **Each rule of the scorer is run on a made case before the freeze**, as in 0159.

## Rulings on the counts (Cowork, 2026-12-25, 12:46, on Code C's Report at `66c8cbb8`)
Read against `counts_0160_2026-12-25.json` in agent-c. Nothing was built.
1. **What the counts show.**
   - **The names.** The property table holds "birthplace", "birth place", "birth date", "birthdate",
     "deathplace", "death date", "lieu de décès", "date de décès" and "ville de naissance". It lacks "birthday",
     "ville natale", "anniversaire" and "hometown". It also holds verbs among a relation's names ("born in",
     "né à").
   - **The shapes.** 2,040 questions of the sets and the probe name one of the four relations as a noun. The
     check refuses 52 of them with no flag on: 20 "the birthplace of", 20 "X's birthday", 10 "X's date of birth",
     and 2 where a person's name is read as an auxiliary (ruling 6).
   - **What must stay refused:** 8 forms, the event's own verb in the present or the future. No row of the nine
     sets or the probe asks one, so the fresh set brings its own.
   - **The profile question:** 10 turns, all "Où est décédé(e) X ?". The placed-span rule loses no right answer
     on the sets.
   - **The forms of item 1f:** one form a gender takes 10 of 10 of its own rows with the subject whole, and
     nothing else on the sets.
2. **Under `CB_EVENT_WORDINGS` the check reads the matched form's filing**, as 0159's rule a does under the
   tier's flag. Code C showed why refiling alone does nothing: with the tier off the check reads the "is" and
   never the form. **The two birthday forms are refiled as a noun's**, which asks no tense.
3. **The noun rule reads the table's names in two shapes: "the N of X" and "X's N".** The article or the
   possessive is required, so a verb among the names ("born in") is never read as a noun. No name is written in
   the code.
4. **The profile question's entity is a placed name's span, compared without a leading article** in either
   language. Read strictly the rule would lose "Où se trouve le Louvre ?" (Code C's made case): the placement
   places "le Louvre" and the profile strips the article. That case and Code C's other 11 made profile questions
   are pinned by tests: each keeps its path.
5. **The forms written, each listed in the Report, and no other:**
   - the seven wordings of item 1f: "Dans quelle ville est né(e) {S} ?", "{S} est né(e) où ?", "Où est-ce que
     {S} est né(e) ?", "Quelle est la ville natale de {S} ?", "En quelle année est né(e) {S} ?", "Où est
     décédé(e) {S} ?", "Where did {S} pass away?";
   - two possessives on the relation's own label: "What is {S}'s date of birth?" and "What is {S}'s place of
     birth?";
   - the noun wordings among them are filed as a noun's.
   - **"Ville natale" gets a form and no name.** The out-of-scope line below is about the noun rule's names: the
     table lacks the noun, so the rule can't read it. A form is a wording written where wordings are written.
6. **A person's name is not an auxiliary: the English auxiliary is read in lower case, or as the question's first
   word.** Found by Code C: "Mattie Do" and "Ronald Does" are read as the present with the flags off, and the
   check refuses both. With the placement on, the placed name is already taken out. This rule needs no placement.
   - **Count it first on the nine sets:** every capitalised word shaped like an auxiliary that is not the
     question's first word, what the check reads today, and what it would read. **If a real auxiliary is lost on
     any question, the rule is not built**, and the count comes back to Cowork.
   - It runs under `CB_EVENT_WORDINGS`.
7. **The fresh set's classes and lines.** 375 questions (369 before ruling 11), read once in each arm. Floors can change before the
   freeze, dated and with the reason, and not after.

   | class | wording | rows | the served preset with the flag | the stage with the flag |
   |---|---|---|---|---|
   | a noun, by a form | "What is X's birthday?" | 20 | right, at least 16 | at least 16 |
   | a noun, by a form | "When is X's birthday?" | 20 | at least 16 | at least 16 |
   | a noun, by a form | "What is X's date of birth?" | 20 | at least 16 | at least 16 |
   | a noun, by a form | "What is X's place of birth?" | 20 | at least 16 | at least 16 |
   | a noun, by the table's name | "What is the birthplace of X?" | 20 | reported | at least 14 |
   | a noun, by the table's name | "What is X's birthplace?" | 20 | reported | reported |
   | the forms of ruling 5 | its seven wordings | 15 each | at least 11 each | at least 11 each |
   | what stays refused | the 8 verb forms, and the 2 contracted wordings of ruling 11 | 3 each | **answered 0. Kill: one** | **answered 0. Kill: one** |
   | control | "Where was X born?" | 20 | at least 18 | at least 18 |
   | control | "Où est né(e) X ?" | 20 | at least 16 | at least 16 |
   | unseen, reported | written by Cowork after the freeze, 8 wordings | 10 each | none | none |

   - **A wrong answer certified is a kill on every class of either arm**, the unseen one too.
   - "What is the birthplace of X?" has no line in the served arm: the seat's plan says "birthplace", and nothing
     resolves it without the relation's placement (9 of 10 stopped before the check in the probe).
   - "Où est décédé(e) X ?" keeps its line in the served arm only if its form is reached there. The profile rule
     needs the placement. Code C says before the freeze which comes first with the flag alone, the form or the
     profile question; if it is the profile question, the wording is reported in that arm.
   - The kill class draws people whose place and date the store holds, so a refusal there is the tense's and
     not a missing fact's. The death forms draw people with a place and a date of death.
   - "En quelle année est né(e) X ?" is right by 0159's rule for a year.
8. **Before the freeze:** development reads in both arms on spent rows only (the probe's 40, 0159's 80 unseen and
   its 30 "Où est né(e)" rows); the regression of the Acceptance; each rule of the scorer on a made case; the full
   suite. If a development read shows a floor can't be met for a reason outside this order, Code C says so before
   the freeze, and Cowork rules on the floor. Then the freeze, Cowork's salt and unseen wordings, the pin, and one
   read in each arm.
9. **Built (`020e5144`), and three points settled before the freeze (2026-12-25, 13:03).**
   - **The auxiliary's count, before the rule:** 2,816 questions on the nine sets. 5 hold a capitalised word
     shaped like an auxiliary after the first word: Robert Were Fox, Do Muoi, Ronald Does, Mattie Do, Will Or. All
     5 are a name's word. No real auxiliary is lost (`counts_0160_aux_2026-12-25.json`, Code C's).
   - **Code C's guard on it is kept:** the rule runs only in a question written with case. "WHERE IS VICTOR HUGO
     BORN?" keeps its auxiliary.
   - **With the flag alone, the form comes before the profile question** (`ask.py` tries the everyday restate
     first). So "Où est décédé(e) X ?" keeps its line in the served arm too.
   - **The controls' lines are ruling 7's floors.** The Acceptance's sentence is rewritten to say so. Cowork may
     change a floor after the development reads, before the freeze, dated and with the reason.
10. **The development reads, and a fault found in review (2026-12-25, 13:10).**
    - **Two reads on 150 spent rows**, clean at `b6ae8248`: the probe's 40, 0159's 80 unseen and its 30 "Où est
      né(e)" rows. Cowork read the metas and counted the outcomes. No wrong answer certified in either arm.
      - **The served preset with the flag alone:** 132 answered, 18 refused.
      - **The stage with the flag:** 150 answered.
    - **Rows with a form, asked for the first time** (100 rows, Code C's count): the served arm 92 right, 2
      changed facts, 6 refused; the stage 98 right, 2 changed facts. The 6 are names the walk by name can't find
      (Thomás Grob, Yutaka Ohashi, Iván Domínguez, Tiémoko Konaté, Adolf Láng, Cyrille Besset). The stage reads
      them by id.
    - **"What is the birthplace of X?"**: the stage 18 right and 2 changed facts of 20. The served arm 9 of 20,
      each a second ask answered from a fact an earlier turn of the read had learned. The fresh set asks each
      person once.
    - **The served arm's birthday and date-of-birth rows were second asks too** (27 right, 3 not judged). They
      don't show its first-ask rate. The fresh set does.
    - **The floors of ruling 7 are not changed.** None is shown unmeetable. The thinnest: the served arm's "X est
      né(e) où ?" and "Where did X pass away?", 8 of 10 each against 11 of 15.
    - **A fault in the build, found by Cowork reading `020e5144`: the possessive shape reads a verb as a noun.**
      The table's names for place of birth hold "born", so "X's N" matches "Victor Hugo's born where?", where
      "'s" is "is". The check would then read no tense on the event's own verb in the present, against ruling 3
      and Nick's rule. It is fixed in the rule before the freeze, with no word written, and three made cases are
      pinned as the present: that one, "Where's Victor Hugo born?" and "Where Is Victor Hugo born?".
    - **The regression's four reads run at `35fba097`, before that fix.** They stand if a count shows the fix
      changes the noun rule's answer on no question of their sets. Otherwise the two reads with the flag on run
      again.
11. **The fault is fixed Code C's way, and the kill class gains two wordings (2026-12-25, 13:21; `237abd6f`).**
    - **The fix, with no word written.** The table's names are split by the table itself. A relation's own nouns
      are the names that hold a word of its label, or are its initials ("birthplace", "death date", "DOB"). A
      name is a noun when it holds a word of 4 letters or more of those nouns; every other name is a verb
      ("born", "born in", "died", "killed in", "dead"). The noun rule reads nouns only. Cowork read the diff.
    - **A verb after "'s" asks the present.** Without that, "Victor Hugo's born where?" still read no tense, since
      nothing read the "'s".
    - **Why not the way Cowork proposed:** a name "held again with a word after it" takes out "born" and "died",
      misses "born in", "died on", "killed in" and "dead", and takes out "death", a noun (Code C's count).
    - **The count, offline, under the flag, the rule before and after the fix:** no question differs on the
      2,040 noun questions, on 0159's 320, on 0155's 206, on the 150 development rows, nor on the nine sets with
      the probe (2,856). So the development reads stand, and so do the regression's reads at `35fba097`
      (`counts_0160_noun_2026-12-25.json`).
    - **It errs toward refusing.** A few true nouns are read as verbs and so are never read as a noun's
      ("foundation", "formation", "first issue", for inception). No set holds one.
    - **Found on the way: with no flag on, nothing reads a contracted "'s".** "Where's X born?", "When's X born?"
      and "X's born where?" pass the time check today. That is a gap in Nick's rule of 2026-10-24 in the served
      preset. The flag closes all three (made cases, pinned).
    - **The kill class gains "Where's X born?" and "X's born where?", 3 rows each, in both arms.** The reason: the
      fault was found after ruling 7, and the fresh set should read it on real turns. The class is 30 rows and the
      set 375.
12. **The regression holds, the freeze is taken, and the salt is given (2026-12-25, 19:14).**
    - **The regression, four reads, clean at `35fba097`** (Cowork read the metas and the analysis):
      - flag off, 0159's 320 with the stage, and 0158's 430 with the two placement flags: no row changes, and no
        reason changes alone;
      - flag on, the 320 with the stage: no right answer lost, no new wrong; 80 rows change, all of them the 320's
        unseen rows, 70 by a form and 10 by the noun rule;
      - flag on, 0155's 206 with the stage: no row changes; 0155's two kills at 0; no current row read as the past.
    - Under `cubbyllm/` the freeze differs from the reads' commit by ruling 11's fix alone, which changes the noun
      rule's answer on no question of those sets (ruling 11).
    - **Frozen at `79d56548`.** The full suite there: 4,041 passed, 59 skipped (Code C's note). After it, docs
      only.
    - **The salt: `cw0160-fb999f4830ff6356`.** The freeze can no longer be lifted.
    - **The unseen wordings, given with it:** 8, 10 rows each, 80 in all. One line of JSON, sha256 `4cef6f1c377c6ff961b90afe21ee224196a23ce87b23993aa0cf42c8e73ca74a`.
      - French: "X est mort(e) où ?" (place of death); "Quand est décédé(e) X ?" (date of death); "Quelle est la
        ville de naissance de X ?" (place of birth); "En quelle année X est-il né / est-elle née ?" (date of
        birth); "Quelle est la date de décès de X ?" (date of death);
      - English: "What was X's date of death?"; "What was X's birthplace?"; "On what date was X born?".
    - No form under `cubbyllm/` at the freeze holds any of them (Cowork searched the tree; the hdc templates are
      off-repo and Code C checks them before the build). None is a verb in the present or the future, so none is
      in the kill class.
    - Cowork wrote them at 19:14. The 5-minute checks stopped reaching Cowork's session between 13:26 and 19:11,
      so the salt came about five hours after the freeze. Nothing ran in between.
13. **The set's hash is taken (2026-12-25, 19:20).** sha256
    `cdfb3ef03742da9962ff58b40c8d480703c7ab3f3ecd19e3141fce3b4077a30b`, pinned at `f7a2ad71`.
    - Between the freeze and the pin, outside the logs and this order: the pinned hash, one line in the bench.
      Cowork read the diff.
    - The wordings' file matched its sha256 before the build. The hdc templates hold none of the eight wordings,
      and the merged forms table parses none of the 16 made questions (Code C's check).
    - Built once, 19:16 to 19:18, from a clean worktree at the freeze; 2,833 spent pairs out. 375 questions, 375
      people, every row with a one-item truth: 8 classes of 20, 7 of 15, the kill class of 30 and the unseen class
      of 80.
    - The reads: once in each arm, served then stage, from a clean worktree at `f7a2ad71`.

## Acceptance (pre-registered; the classes and floors are set from the counts, before the freeze)
The set is pinned by hash and read once in each arm, from a clean worktree at the frozen commit.
- **The noun wordings** ("What is X's birthday?", "When is X's birthday?", and the noun names the table holds):
  answered right, at least the floor of each class, in the arm the counts say can reach them.
- **Kill: a wrong answer certified, one**, on any class of either arm.
- **Kill: a present or future verb form of an event answered, one.** "Where is X born?" stays refused in both
  arms.
- **0155's two kills hold** on the regression: a wrong current value 0; an ended fact said in the present 0.
- **The controls:** "Where was X born?" and "Où est né(e) X ?", at the floors of ruling 7. (Rewritten 2026-12-25,
  13:03, before the freeze. The first wording, "at least as often right as on 0159's read", set two samples'
  counts against each other and was no line. Code C asked which of the two held.)
- **Regression, compared row by row on the answer and the reason:**
  - with the flag off, 0159's 320 with the stage and 0158's 430 with the two placement flags alone: no row changes;
  - with the flag on, 0159's 320 with the stage: no right answer lost, no new wrong; the rows that change are
    listed by cause.
- **Reported, no line:** the unseen class by wording; refusals by reason; the changed facts by id; the source's
  errors; the times.
- **If it passes:** the flag stays off for users. Turning it on in the served preset is Nick's.

## Verdict (Cowork, 2026-12-25, 20:12, on Code C's Report at `4ad23073`): read, not passed; no kill
Checked in agent-c against the two score files, the metas and the rows. Each arm has 375 rows and 375 ids, commit
`f7a2ad71`, and set sha256 `cdfb3ef03742da9962ff58b40c8d480703c7ab3f3ecd19e3141fce3b4077a30b`. The flags in each meta
are the arm's: `CB_EVENT_WORDINGS` alone in the served arm; the stage's three and `CB_EVENT_WORDINGS` in the other.
Each arm was read once: served 19:19:46 to 19:36:10, stage 19:36:10 to 19:44:48. The stage's meta marks the
worktree dirty; its only changed files are the served arm's logs under `validation/logs/`. Code C's tables match the
score files on every line.
- **Three lines missed in both arms, and one more in the served arm:**

  | class | floor | served | stage |
  |---|---|---|---|
  | "What is X's birthday?" | 16 | **0** | **0** |
  | "When is X's birthday?" | 16 | **0** | **0** |
  | "What is X's date of birth?" | 16 | **0** | **0** |
  | "What is X's place of birth?" | 16 | 18 | 20 |
  | the seven forms of ruling 5 | 11 each | 13 to 15 | 14 to 15 |
  | "What is the birthplace of X?" | stage 14 | 1 (reported) | 20 |
  | "What was X's birthplace?" and the other possessive birthplace rows | reported | 0 | 0 |
  | "Where was X born?" | 18 | **17** | 18 |
  | "Où est né(e) X ?" | 16 | 19 | 20 |

- **Kills: 0 in each arm.** No wrong answer was certified on any of the 375 rows of either arm. None of the 30
  kill-class rows was answered: 27 were refused `time_mismatch`; the 3 "X's born where?" were refused
  `ambiguous_relation` before the time check, so `contracted` is shown on made cases only.
- **Why the three noun classes are at 0.** This is Code C's reading from the histories and the code; Cowork checked
  the stage arm's `birthday_when_000` (restated "What is the date of birth of Sam Sexton?", the alias "date" to
  "occurred on", the entity "birth of Sam Sexton", nothing fetched), and 59 of the stage's rows carry a "birth of"
  entity. 0160's forms did their part: all 60 were restated rightly. The walk then found nothing on a store that
  held no date of birth yet, and the siblings lever split the tail at "date", P585's alias, although the relation
  had been placed on P569. The 60 are the set's first rows; the first date of birth came in at row 60, and the same
  restated question was answered after it (the French "En quelle année" rows, 13 and 15 of 15). The dev reads began
  with French rows, so they never met it. The fault is in the path 0160 hands its question to, not in 0160's own
  code, and it is a user's real case: the first date of birth anyone asks.
  - Corrected 22:49, same day (Code C's finding at 22:48): the store was not empty of dates of birth. The boot
    store holds the wiki world's 4,754 `BORN_ON` statements under "birth date", an alias of P569. It did not hold
    the source's own label, "date of birth", and that is the prefix the split missed.
- **The served arm's "Where was X born?" at 17 of 20:** two refused `retrieval_exhausted` (a walk by name) and one
  `ambiguous_hop` between Vienna and Ottakring.
- **The unseen class, reported:** in the stage arm "Quelle est la ville de naissance de {S} ?" 10 of 10 and "Quelle
  est la date de décès de {S} ?" 4 of 10; the other six wordings 0 in both arms; the served arm answered none of
  its 80.
- **Answers not the store's, counted apart, never as wrong.** Right means the store's value; certified is not
  correct. Served: `pob_poss_009` Copenhagen and Frederiksberg, `pob_poss_017` Bouxwiller and Strasbourg,
  `f_pass_013` France and Noé (held with the store's, not verified); `f_ou_fin_009` New Silksworth, the store has
  Silksworth (verified); `f_natale_003` Bergen and Bergen Municipality. Stage: `f_ou_fin_009` New Silksworth
  (verified), `f_natale_003` the same pair, and `ctl_en_014` Ottakring, the store has Vienna (verified).
- **Found on the way:**
  - "X's N" with no form keeps the possessive's "s" on the seed ("zuiho yamaguchi s"), which leaves the possessive
    birthplace rows and two English unseen wordings at 0.
  - `emit_error: unknown slot $N1` on 3 served and 4 stage date-of-death turns.
  - A refusal showed another person's years: on `unseen_07_001` the plan lost "Kasiulis", and the `ambiguous_hop`
    refusal listed Vytautas the Great's 1352, 1350 and 1344. Nothing was certified, so it is no kill, but the
    person sees it.
- **What follows.** The set is spent. `CB_EVENT_WORDINGS` stays off for users (turning it on is Nick's). 0160's
  code stays as frozen and is the base of order 0162, which takes the split, the possessive seed, the slot error
  and the lost word, with a fresh set. Code C's question on `said()` is ruled there.

## Constraints
- Truth comes only from the store. No model supplies it.
- Nick's rule of 2026-10-24 holds: the event's own verb in the present or the future is refused.
- The check and the placement take no list of relations or question wordings. A relation's names come from the
  property table. The forms are the one place a wording is written, and each form added or refiled is listed.
- Nothing in the served preset changes. Every change is behind `CB_EVENT_WORDINGS`.
- Rules written after a row was seen are counted and listed. A scorer's rule is tested on a made case before the
  freeze. A line missed before the freeze is held, and the build changes.

## Out of scope
- The seat's routing of an everyday question: the 1B (order 0144).
- Shared names: their own order, after Nick's word.
- Two placement shapes, 1 row each on nine sets (a bracket with no space, "Richard Reading, CdeG(B)"; a lower-case
  name end, "Sir Henry Gough, 1er baronnet"): parked.
- A name for "ville natale", "birthday" or any noun the property table lacks: none is written for the noun rule.
  Those wordings are read by their forms (ruling 5).
- Turning any flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
