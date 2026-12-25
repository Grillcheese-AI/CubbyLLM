# 0160 — An event named as a noun asks no tense, under any of its names; and the wordings 0159 left refused
status: in progress (Code C, 2026-12-25); taker: Code C; frozen at `79d56548` (13:55); the salt and the unseen wordings, then the set, the pin and one read in each arm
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
- **Item 1, the counts** (2026-12-25, offline, before anything is built). `validation/counts_0160.py` and
  `counts_0160_profile.py`; output `validation/logs/counts_0160_2026-12-25.json`.
  - The tree is 0159's: nothing under `cubbyllm/` or `cubby_serve/` has changed since `059f0363`.
  - Read on the nine spent sets' latest reads and 0159's probe (`probe0159_noun`).
  - Each shape rule was run on a made case first (`tests/validation/test_counts_0160.py`, 5 tests). Two of my own
    bugs were caught before the counts stood: spans compared across two strings, and the feminine rows of (f).
  - **a. The names.** The property table's label and aliases:

    | relation | everyday nouns it holds | it lacks |
    |---|---|---|
    | place of birth (P19) | birthplace, birth place, place of birth, lieu de naissance, ville de naissance (and POB, birth city, birth location, location born, location of birth, pays natal) | **ville natale**, hometown |
    | date of birth (P569) | birth date, birthdate, date of birth, date de naissance (and DOB, birth year, birthyear, year of birth, année de naissance, naissance) | **birthday**, anniversaire, jour de naissance |
    | place of death (P20) | deathplace, death place, place of death, lieu de décès, lieu de mort, lieu du décès (and POD, death location, location of death, lieu de la mort) | none of the list |
    | date of death (P570) | death date, deathdate, date of death, date de décès, date de mort (and DOD, death, year of death, date de la mort, année de la mort, décès, "date of the end") | date du décès |

    - The same relations also hold verbs and participles: born, born in, died, killed in, né à, décédé le, mort à,
      and so on, 6 to 15 a relation. In the three noun shapes, none of them reads as a noun on any question of the
      sets.
    - Three more relations have the aspect `event`: founded by, inception and point in time. A noun rule over every
      event reaches them too.
  - **b. The shapes.** 2,040 questions name one of the four as a noun, and every one asks that relation.
    - **Not refused today:** "the N of X" by the label, 955; "le / la N de X" by the label or an alias, 1,024.
      - The English pass by `noun_tense`.
      - The French pass because, with the tier off, `tense_of` reads no French.
    - **Refused by the check today, with no flag on: 52.**
      - "the birthplace of X" (an alias): 20, read as the present. They are the 320's `unseen_06` and the probe.
      - "X's birthday" (a name the table lacks): 20, in the probe.
      - "X's date of birth" (the label, possessive): 10, in the probe. None of these reached the check: the seat's
        plan stopped them first.
      - **2 French questions read as the present because the name ends in "Do"** (found on the way). They are 0157's
        `r_frame_last_07` "Quelle était la date de naissance de Ronald Does ?" and `r_frame_last_13` "Quel était le
        lieu de naissance de Mattie Do ?". With the flags off, `tense_of` reads the name's "Do" or "Does" as the
        English auxiliary. Under their read's flags the placement takes the name out (`unnamed`), and the second was
        answered right.
    - "la ville natale de X": 10, in the 320. It passes with no flag. Under the stage the check refuses it: `tense_fr`
      reads "est", and the table lacks the noun. On their turns all 10 stopped at the seat's plan.
    - No question of the sets uses "N of X" with no article, "the birth place", "deathplace" or "death date".
  - **c. The forms.** Every table holds forms on the four: `FORMS`, `EVERYDAY` and `INVERTED` do; hdc's templates
    have none. That is 43 forms: 33 in the past, and the same 10 in the present or the future as I counted before.
    - 8 in `FORMS` put the event's own verb in the present or the future: "When is X born?", "Where is X born?",
      "When does X die?", "Where does X die?", "When will X be born?", "Where will X be born?", "When will X die?",
      "Where will X die?".
    - 2 in `EVERYDAY` name a noun the table lacks: "What is X's birthday?" and "When is X's birthday?".
    - **The birthday forms' filing is not what refuses them today.** With the tier off, the check reads no everyday
      form's tense: `form_tense` runs only under `CB_STATEMENT_TIME`. It reads the "is" (`tense_of`), and
      `noun_tense` doesn't know "birthday". Refiling them alone changes them only under the tier, so in the served
      preset's arm the check has to read the form's filing too, under `CB_EVENT_WORDINGS`.
  - **d. What must stay refused:** the 8 verb forms of (c).
    - None reads as a noun by the table's names in the three shapes.
    - **No row of the nine sets or of the probe is one of them**, so the fresh set needs its own kill class.
  - **e. The profile question.**
    - **Its shapes all take an entity after a verb:**
      - `_PROFILE_ASK`: who / what / where with is / was / are / were;
      - `_KNOWN_FOR_EN`, `_WHY_FAMOUS_EN`, `_KNOWN_FOR_FR`;
      - `_FR_PROFILE_ASK`: qui est, qu'est-ce que, où est / se trouve / se situe;
      - `_WHEN_ASK`: what happened in.
    - **Its guards that are lists of words:**
      - `_PARTICIPLES`: 38, checked on the last word;
      - `_TRAIL_PREPS`: 18, on the last word;
      - `_FR_PREDICATE`: 28, on the first or the last word. It holds né, mort, situé, construit, fondé, écrit, créé,
        connu, fait, enterré and découvert with their endings, but not décédé;
      - `_FR_CLAUSE`: 12, anywhere;
      - `_PRONOUN_ENTS`: 27;
      - two lists written in the code: the articles `_strip_article` drops, and " de / du / des / d' " inside a
        French entity.
    - **On the sets, 10 turns took the profile route.** All 10 are the 320's "Où est décédé(e) X ?" and all are
      refused `entity_unresolved`. The placement places the name alone on all 10. The rule would change all 10 and
      **loses no right answer**, since none was answered. (The 320's history holds 3 of them twice: 13 records for
      10 turns.)
    - **The sets hold no profile question answered today, so I made 12 everyday ones** ("Who is Victor Hugo?", "What
      is photosynthesis?", "Où se trouve le Louvre ?", and so on). The placement places every one's entity.
    - **Read strictly, the rule loses "Où se trouve le Louvre ?"**: the placement places "le Louvre", while the
      profile strips the article. `normalize` drops an English article but not a French one. With the article taken
      off both sides, all 12 are kept, so the rule has to compare without the leading article.
  - **f. The wordings the seat stops.**
    - The forms are one per gender: two for each French wording, one each for "Quelle est la ville natale de X ?"
      and "Where did X pass away?".
    - **Each form takes 10 of 10 of its own rows, with the subject whole, and no other question of the sets or the
      probe.** None reads a question wrong.
    - "Où est décédé(e) X ?": the restate is tried before the profile shape (`ask.py`), so a form in `EVERYDAY` takes
      it without the profile rule.
    - **The placement placed the person's name whole on all 60 rows of the six wordings that stopped at the seat.**
      On the 10 "décédé" rows it placed nothing, because the profile route runs no placement.
    - Tense: with the tier off, `tense_of` reads none of the six French wordings, so the check passes them. "Where
      did X pass away?" reads as the past. All seven would be filed past.
    - "la ville natale de" is a noun the table lacks. The out-of-scope line says no name is written for it, and a
      form is a written wording: **your ruling.**
- **Item 2, the build** (`020e5144`, all behind `CB_EVENT_WORDINGS`, off by default; off, the forms and the check
  are as before, pinned in `tests/reasoning/test_event_wordings_0160.py`, 8 tests).
  - **The forms, one by one, with their filing.** Nine wordings, as ruling 3 says, written once a gender where
    French agrees: 14 new form strings. The two birthday forms are moved, not new: 11 wordings in all.

    | relation | form | filing |
    |---|---|---|
    | place of birth | "Dans quelle ville est né {S} ?" / "… est née {S} ?" | past |
    | place of birth | "{S} est né où ?" / "{S} est née où ?" | past |
    | place of birth | "Où est-ce que {S} est né ?" / "… est née ?" | past |
    | place of birth | "Quelle est la ville natale de {S} ?" | noun |
    | place of birth | "What is {S}'s place of birth?" | noun |
    | date of birth | "En quelle année est né {S} ?" / "… est née {S} ?" | past |
    | date of birth | "What is {S}'s date of birth?" | noun |
    | date of birth | "What is {S}'s birthday?", "When is {S}'s birthday?" | noun (moved from present) |
    | place of death | "Où est décédé {S} ?" / "Où est décédée {S} ?" | past |
    | place of death | "Where did {S} pass away?" | past |

    No other form is added or moved; the 8 verb forms keep their present and future filing.
  - **The check reads the matched form's filing** under the flag, as rule a does under the tier
    (`statement_time.form_tense`). A noun filing passes the check, as a noun read by `noun_tense` does.
  - **The noun rule** (`event_wordings.noun`): the relation's English label or alias from the property table, in
    "the N of X" or "X's N". "Born in", "died" and the other verbs among the table's names never read as a noun:
    the rule needs the article or the possessive (pinned on a made case).
  - **A name is not an auxiliary** (`event_wordings.not_names`, in `tense_of`): a capitalised auxiliary-shaped word
    after the first is read as a name's word, only in a question written with case. Count: 5 of 2,816 on the nine
    sets, all a name's word (`counts_0160_aux_2026-12-25.json`).
  - **The profile question** (`event_wordings.profile`, with `CB_PLACE_SUBJECT`): kept only when its entity is a
    placed span, both compared without a leading article in either language. The 12 made questions keep their
    path; "Où est décédé(e) X ?" goes to the form. With the flag alone the form comes first, since `ask.py` tries
    the everyday restate before the profile shape.
  - **Hooks:** one each in `everyday.py`, `statement_time.py`, `question_forms.py` and `ask.py`. `ask.py` stays at
    308 lines (two lines edited in place, none added).
- **Item 3, the harness and the development reads** (`b6ae8248`, `0900863b`, `35fba097`).
  - `validation/bench_0160.py` (the two arms; `--flag-off`; each turn's time read kept), `builders/event_set_0160.py`
    (ruling 7's 369), `builders/dev_0160.py` (the 150 spent rows), `validation/score_0160.py` (each rule on a made
    case: `tests/validation/test_score_0160.py`, 7), `validation/regression_0160.py` (`test_regression_0160.py`, 2),
    `validation/dev_read_0160.py`.
  - **The development reads**, from a clean worktree at `b6ae8248` under the lock, 12:57:51-13:03:42
    (`dev0160_{served,stage}_2026-12-25.jsonl`, `.score0160.json`, and `dev0160_2026-12-25.json`).
    - No kill in either arm.
    - The stage: 143 of 150 right; the other 7 are Madiha Kotb's 3, not judged (no one-item truth), and 4 live
      values not the store's (Fred Testot, as on 0159's read; Kengo Kotani; Andy Currier twice).
    - The served arm: 128 right, 2 live values not the store's, 3 not judged. All 17 refusals are first asks of a name the walk can't find without 0158's
      placement: 10 "What is the birthplace of X?" (the seed lowercased; the turn learns the facts live and
      refuses), 6 form rows (the fetch brings nothing), and Andy Currier's 1 misparse. All are right in the stage.
    - On first asks with a form (100 rows): served 92 right, stage 98.
    - The served birthday and date-of-birth rows are second asks of the same people, so the dev read gives no
      served first-ask rate on them.
- **Item 4, Cowork's fault and its fix** (`237abd6f`; ruling 11, 13:21).
  - **The fault (Cowork, 13:09):** `noun()` took every English name of the relation, and "born" is one. So "Victor
    Hugo's born where?" read as a noun, and the check passed the event's own verb in the present.
  - **The fix, from the table alone** (`event_wordings.split`):
    - the event's own nouns are the names that hold a word of their relation's label, or are its initials;
    - their words of 4 letters or more are the event's noun words;
    - a name is a noun when it holds one; otherwise it is a verb (born, born in/at/on, died, died in/on, killed in,
      dead).
    - `noun()` reads only nouns.
    - `contracted()` reads "'s" before a verb as "is", so `noun_tense` gives the present.
  - **The count** (`counts_0160_noun_2026-12-25.json`), the rule as built against the fix, with every event
    relation: **no question differs** on the 2,040, the 320, the 206, the 150, or the nine sets with the probe
    (2,856). So the flag-on regression reads at `35fba097` and the development reads stand.
  - **Made cases**, refused with the flag, with the tier and without:
    - "Victor Hugo's born where?" by `contracted`;
    - "Where's Victor Hugo born?" by its everyday form's filing;
    - "Where Is Victor Hugo born?" by `FORMS`' own form, the present (the capital "Is" is taken out by the auxiliary
      rule, which that path never reaches).
  - **Ruling 11:** the kill class gains "Where's X born?" and "X's born where?", 3 rows each, on people whose place
    and date of birth the store holds: 30 rows in the class, 375 in the set (`2b5c80c5`). The scorer's kill rule is
    pinned on a made case of each.
  - **The builder's dry run** (a throwaway salt, into the scratchpad, never read): every class full, 295 people for
    295 rows, 2 min 13 s.
- **The freeze** (2026-12-25, 13:55): `79d56548`, master merged in. The full suite at it: 4,041 passed, 59 skipped,
  9 min 40 s, with no other session's run on the machine noted. The code under test is the fix (`237abd6f`); nothing
  under `cubbyllm/` changes after it. The pin (the set's hash in `bench_0160.SET_SHA_PINNED`) is the one commit after.
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
