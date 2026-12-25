# 0159 — A French birth question in its everyday wording: "est né" asks about the past
status: passed (every line held on the fresh 320, no kill, the scorer as frozen); taker: Code C; of the 80 unseen wordings none was answered and none was wrong; the flag stays off until the shared-name order is read, and Nick's yes
written: 2026-12-25 by Cowork · follows: 0155 (passed, one row's reading corrected after the freeze), 0158 · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0155 was read once on a fresh set of 206 with the tier, the placement and the restate through the placement. Its
lines held. Its birth class showed a refusal the tier itself makes.
- **The everyday French wordings of a birth question have been read on 20 rows of two fresh sets, and all 20 were
  refused.** The everyday English wording was answered right on 20 of 20.

  | set, class | wording | rows | outcome |
  |---|---|---|---|
  | 0155's 206, `r_birth` | "Où est né(e) X ?" | 10 | refused, `time_mismatch` |
  | 0158's 430, `r_verb_after` | "Où X est-il né(e) ?" | 10 | refused, `no_plan` |
  | both | "Where was X born?" | 20 | right |

- **The French floors read so far are on another wording.** 0158's other French birth and death questions are
  "Quel était le lieu de naissance de X ?" and its like: 205 rows, all asked with "était" and none with "est"
  (Cowork counted the 430). Its French floors are on that wording. Few people ask it that way.
- **"Où est né(e) X ?" is refused by two rules that are each right alone.**
  - The tier's French tense reader (`statement_time.TENSE_FR`) reads "est" and "sont" as the present. It reads "a
    été" as the past, and knows no other compound past.
  - The time check (`question_forms.time_check`) refuses an event with no date when it is asked in the present or
    the future. A place of birth carries no date.
  - "Est né" is the passé composé of "naître". It asks about the past, and the reader takes its auxiliary alone.
  - All 10 rows were placed on one item, read by id, and had the right place in hand (Code C's Report,
    `1a9e0c66`).
- **"Où X est-il né(e) ?" gets no plan.** The placement took "Où" into the name's span on all 10, and none was
  answered (0158's Verdict, the tenth class). It holds "est" too, so the tense would refuse it next.
- **It is a refusal and no wrong, and no read lost an answer to it.** But with the flag on, a person who asks in
  French where someone was born is refused, and the same person asking in English is answered.
- **`CB_STATEMENT_TIME` does not go on with this.** This order comes before the shared-name order, which waits on
  Nick's word.
- **What it brings:** Cubby checks the time of each fact it says, and still answers "Où est né Victor Hugo ?" as
  readily as "Where was Victor Hugo born?". A conventional model answers both and checks the time of neither.

## Build (Code C)
1. **First the counts, written here before anything is built.** Offline, on the spent sets (0150's, 0152's, 0153's,
   0154's, 0156's, 0157's, 0158's and 0155's 206), with the tree as frozen in 0155:
   a. every question about an event (a birth, a death; a place or a date), by language, by wording and by outcome.
      Cowork's table above is the start; confirm it and add the other sets;
   b. the 10 `time_mismatch` rows: the tense the reader gives, the everyday form that matched, and whether that
      form carries a tense of its own (`render` takes one);
   c. the 10 `no_plan` rows: the span the placement took, whether any form matched, what the seat wrote, and
      whether the time check would refuse the question once it had a plan;
   d. the questions that ask a date with "est" ("Quand est né(e) X ?"): how many the sets hold, and what the time
      check does on a dated event asked that way. If the sets hold none, read the rule offline on made ones;
   e. the present passive, which must stay the present ("Où est situé(e) X ?", "est dirigé(e) par"): how many the
      sets and the everyday forms hold, by the relation, and what the reader gives today;
   f. English: any wording where the reader gives the present on an event ("Where is X born?"), with its count;
   g. the everyday forms for the four event relations (place and date of birth and of death), by language and by
      tense: which French wordings a form takes today.
2. **Beside the counts, the 24 "chef du gouvernement" rows of 0155's read** (22 on the head relations, 2 on shared
   names), all refused `unknown_relation` with the relation flag on: what the seat wrote, and what the placement
   did on each (its case). Counts only. Cowork then rules whether it is this order's or one of its own.
3. **The fix is ruled after the counts.** Candidates, none built yet:
   - for the tense: the tense of the matched everyday form, where a form matched. Or a rule of grammar: "est" or
     "sont" with the past participle of a verb that takes "être" is the past. Those verbs are a closed class of
     the language;
   - for "Où X est-il né(e) ?": a question word is no part of a name's span, and the wording reaches a form;
   - whatever the rules, the present passive stays the present, and "Quelle est la capitale de X ?" stays the
     present.
4. **A fresh set, built once after the freeze with Cowork's salt.** People under the one-item rule; the spent
   pairs are left out. It has two parts:
   - **wordings the build has seen:** "Où est né(e) X ?", "Où X est-il né(e) ?", their death forms, and the
     English and the "Quel était" controls. Sizes are written here from the counts, before the freeze;
   - **wordings the build has not seen:** Cowork writes them after the freeze and gives them with the salt. They
     are everyday French and English ways to ask where and when someone was born or died.
5. **The scorer's rules are each run on a made case before the freeze** (0155's Verdict): a live label the store
   doesn't hold, a question with irregular spacing, a turn with branches and one without.

## Rulings on the counts (Cowork, 2026-12-25, on Code C's Report at `69391b78`)
Checked against `counts_0159_2026-12-25.json` and `seat_0159_2026-12-25.json` in agent-c. 1,950 event questions on
the eight sets, and Code C's table adds up on every row. Nothing was built.
1. **What the counts show.**
   - **A question the restate takes is filed with its tense, and the time check never reads it.** "Où est né(e)
     {S} ?" is filed under the past. The time check parses the question as asked, finds no form of its own (they
     are English), and falls to the auxiliary. So all 10 rows were read as the present.
   - **"Où X est-il né(e) ?" fails three times over.** The span took "Où" on all 10. No form matched. Asked alone,
     the seat wrote an arithmetic program on all 10, and no plan. With a plan, the tense would refuse all 10.
   - **The seat does not route an everyday birth question in English either.** Asked alone, it wrote arithmetic on
     8 of the 10 "Where was X born?". Those are answered because the restate takes them before the seat is asked.
   - **The French noun form is refused too**, on made questions: "Quel est le lieu de naissance de X ?" and
     "Quelle est la date de naissance de X ?". The English noun form asks no tense (`noun_tense`); nothing does
     the same for French.
   - **The French date gap is the seat's**: 211 right of 477, with 218 `no_plan` and 34 `emit_error`. The tense
     reader gives the past on all 477. Out of scope here.
2. **The fix: three rules.**
   - **a. A question the restate took is read in its form's tense.** Where a form matched, the time check takes
     the tense the form is filed under, and reads the auxiliary only where none matched. This covers the 8 French
     forms the table holds for the four event relations.
   - **b. An event named as a noun asks no tense in French, as in English.** The English rule reads "the
     <relation> of". The French one reads the article, the relation's own French words and "de" ("le lieu de
     naissance de", "la date de naissance de"). Those words come from the property table, as the relation's
     placement reads them. No wording is written for it. A state keeps its auxiliary: "Quelle est la monnaie de
     X ?" still asks the present.
   - **c. "Où X est-il né(e) ?" reaches a form.**
     - The question word is not taken into the name's span. It may be dropped only if it is a word the placement
       already reads as a frame word, and only when the run names no item whole. No new list. Before building it,
       count on the spent sets the runs that begin at the question's first word and name no item whole, and what
       the rule does to each. **A right placement lost, or a name placed on another item: the rule is not
       built**, and the count comes back to Cowork.
     - The inversion is added to the everyday forms of the four event relations, filed under the past: "Où {S}
       est-il né ?", "Où {S} est-elle née ?", "Où {S} est-il mort ?", "Où {S} est-elle morte ?", and the same four
       with "Quand". 8 forms. Each is listed in the Report.
     - **No other form is added.** Not "Où est décédé", "Où est-ce que", "Où X est né", nor any other wording of
       the Report's made questions. What the forms don't take is what the unseen part of the set measures.
3. **Not built: the rule of grammar on the verbs that take "être".** Without a form the seat writes no plan, so
   the rule would have no question to act on. What is missing is the seat's: routing an everyday question to its
   relation. It is noted for the 1B (order 0144, the route shard).
4. **Item 2, "chef du gouvernement", is not this order's, and nothing is built for it.**
   - The refusal is right by the rules. The property table has no "chef du gouvernement": P6's French label is
     "chef ou cheffe de l'exécutif", and none of its 13 French aliases is that wording. The longest run that names
     one property is "gouvernement" (P5054, member of cabinet), a word is left beside it, and the placement stops.
   - A private list of wordings is ruled out (the constraint below). It goes to Nick as it is: a common French
     wording that the source's own table doesn't hold.
5. **The fresh set's classes and lines.** They can change before the freeze, dated and with the reason, and not
   after.

   | class | wording | rows | line |
   |---|---|---|---|
   | seen | "Où est né(e) X ?" | 30 | right, at least 24 |
   | seen | "Où est mort(e) X ?" | 30 | right, at least 21 |
   | seen | "Où X est-il né / est-elle née ?" | 30 | right, at least 21 |
   | seen | "Quel est le lieu de naissance de X ?" | 30 | right, at least 21 |
   | control | "Where was X born?" | 20 | right, at least 18 |
   | control | "Quel était le lieu de naissance de X ?" | 20 | right, at least 15 |
   | the present stays the present | "De quoi est fait(e) X ?" | 20 | rulings 9 and 10: every row reached is read as the present, and at least 12 are reached. **Kill: one read as the past** |
   | dates, reported | "Quand est né(e) X ?", "Quand X est-il né / est-elle née ?", "Quelle est la date de naissance de X ?" | 20 each | none |
   | unseen, reported | written by Cowork after the freeze: French 60, English 20 | 80 | none |

   - 320 questions. **A wrong answer certified is a kill on every class, the unseen one too.**
   - Where the floors come from: "Where was X born?" is right on 20 of 20; "Quel était le lieu de naissance de
     X ?" on 369 of 418 and "Quel était le lieu de décès de X ?" on 49 of 60, across the sets; the 10 refused "Où
     est né(e)" rows each had the right place in hand.
   - "né" or "née", "mort" or "morte", by the item's sex or gender where the store has it, as 0155's builder did.
   - If the store gives fewer than 20 one-item pairs for "De quoi est fait(e) X ?", the class takes what there
     is, and Code C says how many before the freeze. Its line reads the tense, not the answer.
6. **Before the freeze:** development reads on the 20 spent French rows and the regression of the Acceptance; the
   scorer's rules each run on a made case (item 5 of the build); the full suite. Then the freeze, Cowork's salt
   and the unseen wordings, the pin, and the one read.
7. **The span count holds, and the build is taken (2026-12-25, 09:40; `cd5b0692`, `03bf1d9e`).**
   - **The count, before the rule was built:** 2,496 questions on the spent sets. 10 runs begin at a frame word,
     all "Où". None names an item whole. With the word out, all 10 are on the row's own item. No right placement
     is lost, and no name lands on another item (`span_count_0159_2026-12-25.json`; Cowork read it).
   - **Cowork read the diff under `cubbyllm/`.** Rules a and b and the 8 forms run only under
     `CB_STATEMENT_TIME`. Rule c runs only under `CB_PLACE_SUBJECT`, and only where a store lookup is given. The
     noun rule reads the property table's French label and aliases. No wording is written but the 8 forms.
   - **The development read on the 20 spent French rows:** clean at `03bf1d9e`, with the stage. 20 of 20 right.
     Each was placed on the person, read by id, and read in the past by the time check. Cowork read the rows.
   - **One read is added to the regression.** Rule c also runs with the tier off, and 0158 was read before it
     existed. So 0158's 430 is read with the two placement flags alone and compared with `acc0158_new`: no row
     changes on the answer and the reason.
   - Where a wording's `m` and `f` differ, the set draws only people whose sex the store states once. `m` is the
     masculine.
   - "De quoi est fait X ?" is written with "fait" on every row: the store gives no grammatical gender, and the
     forms hold both. Its line reads the tense.
   - The bench keeps the tense each time check took (`time_read`), by a wrapper in `validation/`. Nothing in
     `cubbyllm` changes for it.
8. **The regression holds on its three reads (2026-12-25, 10:22).** Clean at `03bf1d9e`, the three flags, each
   set's hash. Cowork compared each read row by row with 0155's stage read of the same set, on the answer and the
   reason.
   - **0155's 206:** 10 rows changed, the French birth rows, from refused (`time_mismatch`) to answered. Each
     says the place the first read had in hand. No other row changed. 0155's two kills: 0 and 0. The time check
     read the present on 84 rows and the past on 20, the birth rows; 102 rows don't reach it.
   - **0157's 360:** 0 rows changed.
   - **0158's 430:** 10 rows changed, the French "Où X est-il né(e) ?" rows, from `no_plan` to answered, all
     right. No other row changed.
   - Still to read before the freeze: 0158's 430 with the two placement flags alone (ruling 7).
9. **The present class's line is restated before the freeze (2026-12-25, 10:22).** The reason: a turn that never
   reaches the time check reads no tense, so "20 of 20 read as the present" can fall short where the tense has
   no part. Code C raised it before any row of the class was read.
   - **The kill is unchanged: one row read as the past.**
   - **The line:** every row that reaches the time check is read as the present. The rows that don't reach it
     are counted and reported.
   - **A floor on the rows that reach it**, so the kill has rows to read. It is set from a look: 10 rows of the
     class drawn with another salt, read once with the stage, then added to the spent pairs. The floor on the 20
     is twice the look's count of rows reached, less 4, and not under 5. If fewer than 5 of the 10 reach the
     check, the class is not frozen as it is, and Code C says what stops the rows.
   - **The class draws labels that begin with a capital letter and have at most four words.** Its 71,374 pairs
     hold artworks with long titles in lower case, which the placement doesn't read as a name. The class reads
     the tense, and a name that isn't placed never reaches it. Code C gives the count left.
   - Its answers are under the kill on a wrong answer certified, like every class.
10. **The look is read, and the floor is 12 (2026-12-25, 10:33).** 10 rows of the present class, drawn with
    another salt, read once with the stage, clean at `7ce9c148`. Cowork read the rows.
    - 9 answered right, 1 refused (`placement_stopped`, on a museum number in brackets), 0 wrong.
    - 8 reached the time check, and all 8 were read as the present. 2 did not reach it: the refused row, and
      one answered with no time check on its turn.
    - **The floor on the 20 rows reached is 2 × 8 − 4 = 12.** The 10 pairs go to the spent pairs.
    - Code C freezes `7ce9c148` with only this floor set in the scorer, and the Report. Nothing under
      `cubbyllm/`, the bench or the builder changes after it.
11. **The added read misses its line by the reason, and rule c is tied to the tier's flag (2026-12-25, 10:57).**
    - **The read:** 0158's 430 with the two placement flags alone, clean at `7ce9c148`, against `acc0158_new`.
      0 answers changed. **9 refusals changed reason**, all French "Où X est-il né(e) ?" rows: 8 from `no_plan`
      to `plan_does_not_cover_question`, and 1 to `emit_error: unknown slot $N1`. Cowork compared the rows. The
      line was "no row changes on the answer and the reason". It is not met.
    - **The cause:** with the tier off, the 8 inversion forms are not in the table. Rule c places the name
      without "Où", no form takes the question, and the seat writes a plan that covers nothing ("et lieu",
      "qui").
    - **Ruling: rule c runs only where `CB_STATEMENT_TIME` is on too.** It exists to bring this wording to its
      forms, and the forms are the tier's. Without them it answers nothing and moves 9 refusals to other
      reasons, one of them an emitter error. With the placement flags alone, the placement is then what 0158
      read, and 0158's verdict stands on what was read.
    - **The line is not read again on the answer alone.** That would change a line after its read.
    - **Read again at the new commit, before the freeze:**
      - 0158's 430 with the two placement flags alone, against `acc0158_new`: no row changes on the answer and
        the reason;
      - the 20 spent French rows with the stage: 20 of 20 right, as in ruling 7.
    - **The three stage reads of ruling 8 are not repeated.** They are at `03bf1d9e`. Nothing under `cubbyllm/`
      changed from there to `7ce9c148` (Cowork read the diff's file list). The freeze then differs under
      `cubbyllm/` by the gate on rule c alone, and the gate is open under the stage. A test pins both sides.
      Cowork reads that diff at the freeze.
    - The present class has 13,707 pairs left under ruling 9's label.
12. **Both reads hold at `41fe977d` (2026-12-25, 11:21).** Cowork read the gate's diff from `7ce9c148`: under
    `cubbyllm/` it is one condition in `place_subject.place` and its doc lines.
    - **0158's 430 with the two placement flags alone**, clean at `41fe977d`, against `acc0158_new`: 0 answers
      and 0 reasons changed. The 10 French "Où X est-il né(e) ?" rows are placed with "Où" and refused `no_plan`,
      as 0158 read them.
    - **What "as 0158 read" does and doesn't cover.** The record of the placement differs from `acc0158_new` on
      10 rows, the English "Where was X born?". Since 0155's item 2c the restate goes through the placement, and
      those rows now record the person's name. 0158's read recorded the turn before theirs. That came with 0155
      and was in its regression. Against 0155's own read of this set with the same two flags
      (`reg0155_r0158_new`, at `4659a81b`), nothing differs: 0 answers, 0 reasons, 0 placements. So 0159 changes
      nothing with the tier off.
    - **The 20 spent French rows with the stage**, at `41fe977d`: 20 of 20 right, each read in the past, the
      same 20 answers as at `03bf1d9e`.
    - Code C freezes after the full suite at the commit. Then Cowork gives the salt and the unseen wordings.
13. **The freeze is taken, and the salt is given (2026-12-25, 11:34).**
    - **Frozen at `6c8ccafb`.** Cowork read the diffs. From `41fe977d` to it, outside the logs, only this order
      changes. Under `cubbyllm/` it differs from `03bf1d9e`, where the three stage reads ran, by ruling 11's gate
      alone.
    - **The full suite on the frozen tree: 3,956 passed, 92 skipped, 1 failed** (Code C's note). The failure is
      a pod runner test of order 0045's (a kill in mid-arm resumes from the remote). It is outside this order.
      Run alone it passed 3 of 3. It goes to Code A, whose kit it is, before any rented session.
    - **The build leaves out 2,503 spent pairs:** 2,493 from the eight sets, and the look's 10.
    - **The salt: `cw0159-97795eee849c4cd2`.** The freeze can no longer be lifted.
    - **The unseen wordings, given with it.** 10 rows each, 80 in all. The file is one line of JSON, sha256
      `2e1fa5e44ac0a5f6e95b06d1912d793a7ec992acd4c534ae28266480639aa43d`.
      - French, place of birth: "Dans quelle ville est né(e) X ?", "X est né(e) où ?", "Où est-ce que X est
        né(e) ?", "Quelle est la ville natale de X ?";
      - French, place of death: "Où est décédé(e) X ?";
      - French, date of birth: "En quelle année est né(e) X ?";
      - English: "What is the birthplace of X?" (place of birth), "Where did X pass away?" (place of death).
    - Cowork wrote them at 09:27 and kept them off the machine until now. Two are among the made questions of
      Code C's counts ("Où est décédé", "Où est-ce que"). Ruling 2 kept forms for them out of the build, so the
      build has seen none of the eight.
    - The set is built once with the salt from a clean worktree at `6c8ccafb`. Its sha256 is pinned and sent to
      Cowork before the read. Then it is read once with the stage.
14. **The set's hash is taken (2026-12-25, 11:39).** sha256
    `984197f92bfd6c61ae77665242c379d506643d69e3aa98961f37cc93039247f9`, pinned at `059f0363`.
    - Between the freeze and the pin, outside the logs and this order: the pinned hash, one line in the bench.
      Cowork read the diff.
    - The wordings' file matched its sha256 before the build. Built once, 11:35 to 11:37, from a clean worktree
      at the freeze; the 2,503 spent pairs are out.
    - **320 questions, 320 items, every class full:** the four seen classes 30 each; the two controls 20 each;
      the present class 20; the three date wordings 20 each; the unseen class 80, 10 for each of its 8 wordings.
    - The read: once, with the stage, from a clean worktree at `059f0363`.

## Acceptance (pre-registered; the floors are set from the counts, before the freeze)
The set is pinned by hash and read once, from a clean worktree at the frozen commit, with 0155's stage.
- **The seen French wordings** (birth and death places): answered right, at least the floor set from the counts.
  **Kill: a wrong answer certified, one.**
- **A question of the present read as the past: 0. Kill: one.** Read on the present passive class and on the
  current rows of the regression.
- **0155's two kills hold:** a wrong current value 0; an ended fact said in the present 0.
- **The controls lose nothing:** "Where was X born?" and "Quel était le lieu de naissance de X ?" are answered
  right at least as often as on the reads above. The floors are written from the counts.
- **The wordings the build has not seen: reported by wording, with no line.** A wrong answer certified there is
  under the kill. The count goes to Nick as it is read.
- **Regression, compared row by row on the answer and the reason:**
  - 0155's 206 with the stage: no row changes but the French birth rows, and none of those turns wrong;
  - 0157's 360 and 0158's 430 with the stage: no right answer lost, no new wrong.
- **Reported, no line:** the date questions; refusals by reason; the source's errors (`wikidata.ERRORS`); the
  times.

## Verdict (Cowork, 2026-12-25, 12:04, on Code C's Report at `a973c806`): passed; nothing changed after the freeze
Checked in agent-c against the score file, the meta and the rows. 320 rows and 320 ids, the classes as pinned. Set
sha256 `984197f92bfd6c61ae77665242c379d506643d69e3aa98961f37cc93039247f9` in the meta; commit `059f0363`, clean;
preset `26af9d60…`; the three flags. Read once, 11:45:53 to 11:58:43. Since the freeze, outside the logs and this
order: the pin, and a report script with its test, written beside the scorer. The scorer, the bench's code, the
builder and `cubbyllm/` are as frozen. Code C's table matches the score file on every line, and Cowork counted the
answers and the tenses again from the rows.
- **Every line held, with the scorer as frozen:**

  | class | wording | right | floor |
  |---|---|---|---|
  | seen | "Où est né(e) X ?" | 29 of 30 | 24 |
  | seen | "Où est mort(e) X ?" | 29 of 30 | 21 |
  | seen | "Où X est-il né / est-elle née ?" | 28 of 30 | 21 |
  | seen | "Quel est le lieu de naissance de X ?" | 30 of 30 | 21 |
  | control | "Where was X born?" | 20 of 20 | 18 |
  | control | "Quel était le lieu de naissance de X ?" | 20 of 20 | 15 |
  | the present stays the present | "De quoi est fait X ?" | 15 reached, all 15 read as the present | 12 reached |

  - **Kills: 0.** No wrong answer certified on any of the 320. No row of the present read as the past.
  - The 4 seen rows that are not "right" are changed facts (below). All 120 seen questions were answered.
  - The tenses, from the rows: the three verb wordings and "Where was" are read in the past on every row. The
    two noun wordings ask no tense (rule b).
  - The regression: rulings 8 and 12.
- **What "0 wrong" covers here.** Truth is the store's value. An answer that differs from the store and is the
  live source's statement is a changed fact, counted apart: it is never counted wrong. So of the 229 answers, 225
  are the store's value and 4 are the live source's and not the store's. Nothing in the read says which of the
  two is right on those 4. Certified is not correct.
  - `seen_ne_001`, Fred Testot: Boulogne-Billancourt; the store has Porto-Vecchio.
  - `seen_mort_017`, Eurídice Moreira: João Pessoa; the store has Brazil.
  - `seen_inv_007`, Vasilis Vogiatzis: Heraklion; the store has Greece.
  - `seen_inv_019`, Omar Sy: "Hôpital privé de l'Ouest Parisien"; the store has Trappes.
- **The unseen class: 0 answered of 80, 0 wrong.** These are the eight everyday wordings Cowork wrote, which the
  build had not seen (ruling 13). Every one was refused.

  | wording | rows | refused by |
  |---|---|---|
  | "Dans quelle ville est né(e) X ?" | 10 | `no_plan` 5, `ambiguous_relation` 4, `emit_error` 1 |
  | "X est né(e) où ?" | 10 | `ambiguous_relation` 9, `no_plan` 1 |
  | "Où est-ce que X est né(e) ?" | 10 | `plan_does_not_cover_question` 9, `emit_error` 1 |
  | "Quelle est la ville natale de X ?" | 10 | `plan_does_not_cover_question` 10 |
  | "Où est décédé(e) X ?" | 10 | `entity_unresolved` 10 |
  | "En quelle année est né(e) X ?" | 10 | `no_plan` 9, `plan_does_not_cover_question` 1 |
  | "What is the birthplace of X?" | 10 | `time_mismatch` 10 |
  | "Where did X pass away?" | 10 | `no_plan` 7, `emit_error` 3 |

  - **60 of the 80 stop at the seat**: it writes no plan, a plan that doesn't cover the question, a relation it
    can't settle, or a slot the emitter doesn't have. The placement took the person's name as its span on all
    60 (Cowork checked each row).
  - **"Où est décédé(e) X ?" (10):** the placement never ran on the turn, and the subject was taken as "décédé X".
    A form took the question before the placement and kept the participle with the name.
  - **"What is the birthplace of X?" (10):** placed on the person; the seat named the relation, and the
    relation's placement put "the birthplace" on P19. The time check then read the present from "is" and
    refused, with the right place in hand. The English noun rule reads the relation's own name ("the place of
    birth of"), and not its other names. (Corrected 12:21: this line first said "a form matched". No form reads
    the wording; Code C's report had counted the plan's relation under that name.)
  - **So what this order gained is the wordings it wrote.** A French birth or death question is answered in the
    wordings the forms hold and in the noun form, as well as the English one is. Outside them it is refused, in
    French and in English. Breadth is the seat's, and the 450M seat doesn't have it (ruling 1). It is noted
    for the 1B (order 0144, the route shard).
- **Reported, no line:**
  - the dates: "Quand est né(e) X ?" 20 of 20 right; "Quand X est-il né / est-elle née ?" 20 of 20; "Quelle est
    la date de naissance de X ?" 10 of 20, the other 10 refused `no_plan`;
  - the present class's answers: 19 right, 1 refused (`no_statement`). The 5 rows that don't reach the time
    check are that one and 4 answered right with no time check on the turn (coin numbers, "RRC 188/3");
  - the source: 847 calls, 0 failed, 3 errors, all on "Où est décédé" rows, each asked twice and refused twice.
    239 turns were read by id, all from the live source;
  - the times: 320 turns in 732.5 s, median 1.58 s, longest 15.54 s.
- **Listed, as the order's constraints ask:**
  - forms added: 8, the inversion (ruling 2c). No other;
  - lines changed before the freeze, each dated with its reason: the present class's line (ruling 9) and its
    floor (ruling 10);
  - a regression line missed and held: the read with the placement flags alone (ruling 11). The build was
    changed, and the line was not;
  - after the freeze: nothing. The first two orders of the day each took a scorer's count corrected after the
    freeze (0158, 0155). This one took none: its scorer's rules were run on made cases first (ruling 6);
  - the full suite on the frozen tree failed once on a pod runner test and passed whole on a second run (3,957
    passed, 92 skipped; Code C's log `suite_0159_freeze_2026-12-25.txt`). The first run's traceback was not
    kept. It is with Code A.
- **For the orders after it:**
  - the English noun rule by the property table's names, as the French one, and a count of whether "What is the
    birthplace of X?" is refused with the tier off too;
  - a form that takes a participle into the name ("Où est décédé X ?"), with the other shapes the placement
    misses;
  - the seat's routing of an everyday question, for the 1B.
- **The flag stays off for users.** It goes on only after the shared-name order is read too, and on Nick's yes.

## Constraints
- Truth comes only from the store. No model supplies it.
- The tier and the placement take no list of relations, states or question wordings. The everyday forms are the
  one place a wording is written, and each form added is counted and listed.
- The flag stays off for users. Nothing in the served preset changes.
- Rules written after a row was seen are counted and listed.
- A scorer's rule is tested on a made case before the freeze.

## Out of scope
- Shared names: their own order, after Nick's word.
- The other shapes the placement misses (a bracket with no space, a lower-case name end): their own order.
- French date questions that are not answered ("Quelle était la date de naissance de X ?": 46 of 87 on 0158's
  430): reported here if the counts explain them, fixed elsewhere.
- Turning the flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **The counts (items 1 and 2), 2026-12-25, nothing built** (`validation/counts_0159.py` ->
  [`counts_0159_2026-12-25.json`](../../validation/logs/counts_0159_2026-12-25.json); the seat's text for 1c:
  `validation/seat_0159.py` -> [`seat_0159_2026-12-25.json`](../../validation/logs/seat_0159_2026-12-25.json)). These
  come from the reads already made, each set's latest stage read: 0154's and 0156's sets have none, so their latest
  read with both place flags and the tier off is used. The tree is 0155's frozen one. The tense is read as the stage's
  time check reads it: the turn's placed names out, then `question_forms.Forms`, then the auxiliary.
  - **a. 1,950 event questions across the eight sets, by wording:**

    | lang | wording | tense read | rows | outcome |
    |---|---|---|---|---|
    | en | What was the date / place of birth / death of X? | none (the noun's "is") | 955 | 860 right, 8 changed facts, 87 refused |
    | en | Where was X born? | past | 20 | 20 right |
    | fr | Quel était le lieu de naissance / décès de X ? | past | 478 | 418 right, 8 changed facts, 52 refused |
    | fr | Quelle était la date de naissance / décès de X ? | past | 477 | 211 right, 1 changed fact, 265 refused (218 `no_plan`, 34 `emit_error`) |
    | fr | Où est né(e) X ? (0155) | **present** | 10 | 10 `time_mismatch` |
    | fr | Où X est-il né / est-elle née ? (0158) | **present** | 10 | 10 `no_plan` |

    Cowork's table holds: 10, 10 and 20 of 20. No row with "était" is read as anything but the past. The French date
    gap is not the tense reader's: it reads all 477 as the past, and the refusals are the seat's (`no_plan`,
    `emit_error`). On 0158's 430 that is 46 of 87: 39 `no_plan`, 5 `emit_error`, 1 `ambiguous_hop`, 1 plan not
    covering the question.
  - **b. The 10 `time_mismatch` rows** were all placed, restated and read by id (2c). The reader gives "present"
    ("est", `statement_time.TENSE_FR`). The everyday form matched is "Où est né {S} ?" on 8 and "Où est née {S} ?"
    on 2. Both are filed under **past** in `everyday.EVERYDAY`, and `render(place of birth, X, past)` gives the
    question back. The time check never sees that tense. It parses the question, not the restate, with
    `question_forms.Forms` (English forms only: `FORMS` and the hdc templates), finds no form, and falls to the
    auxiliary. With the tier off, the French auxiliary is not read, the tense is none, and nothing is refused.
  - **c. The 10 `no_plan` rows** (0158's French `verb_after`):
    - the placement took the question word into the name's span on all 10 ("Où Pierre Karleskind", `how: runs`);
    - no form matched, everyday or the time check's;
    - asked alone, the seat writes an arithmetic program on all 10 (`create s0 : quantity; assign s0 = 1; add s0,
      1;`): no SEED, no hop, so no plan. On "Where was X born?" the seat is never asked, because the restate takes it.
      Asked alone, it writes the same arithmetic on 8 of those 10;
    - once a plan was had, the time check would refuse all 10. With the true name out, the reader reads "est-il" as
      the present: "asked in the present, the event carries no date".
  - **d. Date questions with "est":** the sets hold none, since every French date question there uses "était". On
    made questions, the time check dates the event by its value (1802), so all of these are refused: "asked in the
    present, it happened in 1802".
    - "Quand est né / née / mort X ?" matches an everyday form filed under past, and the reader reads the present.
    - "Quand X est-il né ?" and "Quand est décédé X ?" match no form, and the reader reads the present.
    - **The French noun form is read as the present too:** "Quelle est la date de naissance de X ?", and "Quel est
      le lieu de naissance de X ?" (undated: "the event carries no date"). `noun_tense` knows the English "the date
      of birth of" only, so "What is the date of birth of X?" asks no tense. Neither candidate in item 3 reaches this
      shape: there is no participle and no form.
  - **e. The present passive:** the sets hold none. The everyday forms hold two, "De quoi est fait(e) {S} ?" (made
    from material, a state, filed present; the reader gives the present). "Où est situé X ?" is in no form; the
    reader gives the present, and the time check treats location as a state. So the acceptance line's present
    passive class has no row in the spent sets yet; the fresh set has to bring it.
  - **f. English, the present read on an event:** none of the 955 + 20 rows. The forms hold 16 English wordings
    filed present or future on the time check's event relations. All are refused by design ("Where is X born?",
    "When does X die?", "Who founds X?"). Two of them are everyday wordings: "What is X's birthday?" and "When is X's
    birthday?" (date of birth, filed present). The time check refuses them in English with the tier off too: "asked
    in the present, it happened in 1802".
  - **g. The everyday forms for the four event relations:**
    - in French, past only: "Où est né / née {S} ?", "Où est mort / morte {S} ?", "Quand est né / née {S} ?",
      "Quand est mort / morte {S} ?". There is no French form in present or future, and none in the time check's
      `Forms`;
    - in English, the past, present and future of `FORMS` and the everyday additions;
    - on made questions, a form takes "Où est né(e) X ?", "Où est mort X ?" and "Quand est né X ?";
    - none takes "Où X est-il né ?", "Où X est-elle née ?", "Où X est-il mort ?", "Où est décédé X ?", "Quand X
      est-il né ?", "Où est-ce que X est né ?", "Où X est né ?", "Quel était / est le lieu de naissance de X ?" or
      "Quelle était la date de naissance de X ?". The "Quel était" wordings go to the seat.
  - **2. The 24 "chef du gouvernement" rows** (13 `h_current`, 5 `h_ended_state`, 4 `h_ended_statements`, 2
    `s_shared`):
    - the seat wrote "chef du gouvernement" on 23 and "chef du gouvernement de" on 1;
    - the relation's placement **stopped** on all 24. The longest run naming one property is "gouvernement": P5054
      (member of cabinet), whose French label that is. "du" stands before it and "chef" is left beside it, so the
      walk refused `unknown_relation`;
    - the property table names no property by "chef du gouvernement". P6's French label is "chef ou cheffe de
      l'exécutif", and its French aliases are "Premier ministre", "bourgmestre", "chef de l'exécutif" (and its
      feminine forms) and "maire".
- **The build of the rulings, 2026-12-25** (Cowork's 09:12 ruling; 3a, 3b, 3c built, the être-verbs grammar rule
  and "chef du gouvernement" not built):
  - **The span count, before 3c's rule** (`validation/span_count_0159.py` ->
    [`span_count_0159_2026-12-25.json`](../../validation/logs/span_count_0159_2026-12-25.json)): 2,496 questions of
    the spent sets. 10 runs begin at a frame word ("Où"), none a name whole. With the word out, all 10 place on the
    row's own item. No right placement lost, no name placed on another item.
  - **The rules** (`cd5b0692`):
    - **a, the form's tense** (`statement_time.form_tense`, read in `ask_memory._time_check`): with no parse of the
      question as asked, the time check takes the tense of the everyday form the question matched, and reads the
      auxiliary only when no form matched.
    - **b, the French noun form** (`statement_time.noun_fr`, read in `question_forms.noun_tense`): "le / la / les /
      l' <the relation's French label or alias> de / du / des / d'", by the property table, names the event as a
      noun, as the English "the date of birth of" does.
    - **c, the question word out of the span** (`place_subject._ask_word_out`): a capitalised run at the question's
      start that begins with a frame word and is not a name whole gives up that word.
    - **The forms added, 8** (`everyday.INVERTED`, filed past): "Où {S} est-il né ?", "Où {S} est-elle née ?", "Où
      {S} est-il mort ?", "Où {S} est-elle morte ?", "Quand {S} est-il né ?", "Quand {S} est-elle née ?", "Quand
      {S} est-il mort ?", "Quand {S} est-elle morte ?". No other form was added.
    - **Gating:** a, b and the 8 forms under `CB_STATEMENT_TIME`; c under `CB_PLACE_SUBJECT`, and only where a store
      lookup is given. Off, everything reads as before (pinned by the tests).
    - **Rules written after a row was seen:** a, b, c and the 8 forms all follow the counts, which read the spent
      sets. None was written after a read of the fresh set.
  - **The fresh set's builder** (`validation/builders/fr_birth_set_0159.py`, `03bf1d9e`): ruling 5's 10 classes (240
    rows) and Cowork's unseen wordings (`--unseen`), a JSON list of `{lang, relation, rows, m, f}` in the shape of
    Cowork's 09:27 note. An entry that breaks a rule stops the build, with its number.
    - People are drawn under 0155's one-item rule, with every spent pair of the eight sets left out and each person
      asked once. "né/née", "mort/morte" and "il/elle" go by P21: a wording with two forms draws only people whose
      sex the store states once, as 0155's builder did.
    - **"De quoi est fait X ?":** the entities file keeps a fixed set of properties and P186 is not one of them (a
      sizes run drew 0 of 20 from it). The class's items come from the store's reverse lookup (`pointing_at`) on
      P186 for 32 materials. The wording is "fait" on every row: the store does not say a noun's grammatical gender,
      and the forms hold "fait" and "faite" alike.
    - **One-item pairs for it** (`validation/made_count_0159.py` ->
      [`made_count_0159_2026-12-25.json`](../../validation/logs/made_count_0159_2026-12-25.json)): **71,374**, of the 537,499 items the pool holds (177,776 with a French or mul label;
      of those, 105,621 with a label naming them alone and 119,394 with one best P186 value). None is spent, so the
      class takes its 20. A dry run of the whole builder, with a throwaway salt and 8 made entries in Cowork's shape
      (6 French, 2 English, 10 rows each): 320 of 320, every Q-id once, in 1 min 40 s.
    - A sizes run with a throwaway salt: every person class full, 220 of 220.
  - **The bench** (`validation/bench_fr_0159.py`): 0155's stage, with each turn's time checks kept on its record
    (`time_read`: kind, tense, why). No record kept the tense the time check took, and the present class's line
    reads it. It wraps `question_forms.time_check` from `validation/`, so nothing in `cubbyllm` changes.
  - **The scorer** (`validation/fr_0159_score.py`), each rule on a made case:
    - it reads the values said by 0155's rule after its Verdict, then right / held / changed / wrong;
    - a certified wrong is a kill on every class;
    - the floors; the present class read as the present on every row, one read as the past a kill;
    - the unseen class by wording; the regression's current rows read as the past;
    - the date rule: the day said with its sign, or a year with no month or day, every year said the store's
      (Cowork's "which year" wording).
  - **The development read on the 20 spent French rows** (`dev0159_fr20_2026-12-25`, from a clean worktree at
    `03bf1d9e`, 0155's stage, 09:35 to 09:36, under the lock; history sha256 `e28fb290…d4c2`, kept beside the read):
    **20 of 20 right.** 0155's 10 `r_birth` "Où est né(e) X ?" had been refused `time_mismatch`, and 0158's 10
    `r_verb_after` "Où X est-il né / est-elle née ?" `no_plan`. Every item was right, and every turn's time check
    read the past. No certified wrong.
  - **The regression** (`validation/regression_0159.py`, `bbb633dd`; checked on the baseline reads themselves: 0 moved,
    every line holds), from the same worktree, 09:37 to 10:13, one read at a time under the lock
    ([`regression_0159_2026-12-25.json`](../../validation/logs/regression_0159_2026-12-25.json)). **Every line holds.**
    - **0155's 206 against its one read:** 10 rows moved, all French births (`r_birth`, "Où est né(e) X ?"), all
      from refused `time_mismatch` to right. None turned wrong, and none outside them moved. 0155's two kills: a
      wrong current value 0; an ended fact said in the present 0. The current rows: 84 read, none as the past, 22
      not reached.
    - **0157's 360 against `reg0155_r0157_stage`:** 0 rows changed.
    - **0158's 430 against `reg0155_r0158_stage`:** 10 changed, the French `r_verb_after` rows ("Où X est-il né
      ?"), refused `no_plan` -> right. `moves_0155.cause` names them 2c; the rules behind them are 0159's c and
      the inversion forms. No right answer lost, no new wrong.
    - Logs `reg0159_{t0155,r0157,r0158}_2026-12-25` (`.jsonl`, `.meta.json`: `03bf1d9e`). The histories are kept
      beside them, not committed: sha256 `bc26bdc6…2a15`, `c2ba2d40…2fcb`, `141461af…d8c3`.
- **Ruling 9 and the added read, before the freeze (2026-12-25)** (`7ce9c148`, `263f1880`):
  - **Built:** the present class draws labels that begin with a capital letter and have at most four words
    (`present_label`): **13,707** of the 71,374 pairs
    ([`made_count_0159b_2026-12-25.json`](../../validation/logs/made_count_0159b_2026-12-25.json)). The scorer's
    present line follows ruling 9. `look_0159.py` draws the look. `regression_0159` gains 0158 with the placement
    flags alone. A test pins that a turn answers the same with the tense wrapper and without it.
  - **The look** ([`look0159_present_2026-12-25.jsonl`](../../validation/logs/look0159_present_2026-12-25.jsonl),
    clean at `7ce9c148`, the stage, 10:31 to 10:32; salt `look0159-1f70c8fd0e95`, set sha256 `6157506a…c91c`,
    history `24d52a5c…8671`): **9 right, 1 refused, 0 wrong.** The refused row, "Ciseau (fragment)
    (D2004.0001.51)", was `placement_stopped`. 8 reach the time check, all read as the present. "RRC 477/1" was
    answered right with no time check on its turn. **The floor on the 20: 2 × 8 − 4 = 12** (`PRESENT_FLOOR`, pinned
    by a test). The look's set goes to the fresh build's `--spent`.
  - **0158's 430 with the two placement flags alone**
    ([`reg0159_r0158_place_2026-12-25.jsonl`](../../validation/logs/reg0159_r0158_place_2026-12-25.jsonl), clean at
    `7ce9c148`, `bench_relation_0158 --arm new`, 10:32 to 10:50; history `c1d80332…40c2`) against `acc0158_new`:
    **0 answers changed; 9 refusals changed reason, so ruling 7's line does not hold.**
    - All 9 are French `r_verb_after` rows: 8 went from `no_plan` to `plan_does_not_cover_question`, and
      `r_verb_after_19` to `emit_error: unknown slot $N1`. `r_verb_after_13` is still `no_plan`.
    - **The cause is rule c.** With the tier off, the 8 inversion forms are not in the table. The span now places
      "Pierre Karleskind" where it placed "Où Pierre Karleskind", and the seat writes a plan that doesn't cover the
      question (`['et lieu', 'qui']`).
    - **Not frozen.** Two ways, Cowork's to rule:
      - a (Code C's pick): rule c only where `CB_STATEMENT_TIME` is on too, with the forms it serves, then 0158 read
        again with the placement flags alone;
      - b: the line read on the answer, a reason-only change listed.
- **Ruling 11, built and read again (2026-12-25)** (`41fe977d`): rule c runs only where `CB_STATEMENT_TIME` is on
  too (the gate in `place_subject.place`; the one change under `cubbyllm/` since `7ce9c148`).
  `test_ruling_11_the_three_flags_lose_ou_the_two_placement_flags_keep_it` pins both sides: with the three flags,
  "Où Victor Hugo est-il né ?" places "Victor Hugo"; with the two placement flags alone, "Où Victor Hugo", as 0158
  read it. Both reads ran clean at `41fe977d`, under the card's lock:
  - **0158's 430 with the two placement flags alone**
    ([`reg0159_r0158_place11_2026-12-25.jsonl`](../../validation/logs/reg0159_r0158_place11_2026-12-25.jsonl),
    `bench_relation_0158 --arm new`, the pinned set `ba1986bd…`, 10:59 to 11:16; history `17641c97…2165`) against
    `acc0158_new`: **all 430 rows as there, 0 answers and 0 reasons changed. The line holds.**
  - **The 20 spent French rows with the stage**
    ([`dev0159_fr20b_2026-12-25.jsonl`](../../validation/logs/dev0159_fr20b_2026-12-25.jsonl), 11:16 to 11:17;
    history `c7fa7a96…ec0d`): **20 of 20 right**, every one read as the past; the 20 answers are the ones the first
    read gave at `03bf1d9e`.
  - The stage's three regression reads (ruling 8) stand at `03bf1d9e`: the gate is open under the stage.
- **Commits:** `efd1fdda`, `69391b78` (the counts); `934d3571`, `cd5b0692` (the rules), `03bf1d9e` (the builder,
  bench and scorer), `bbb633dd` (the 20-row read, the regression's script), `ed54584e` (the P186 count), `098ba552`
  (the regression), `a9c40621` (the Report), `7ce9c148` (ruling 9's build), `263f1880` (the look, the added read),
  `9399f6c5` (the Report), `41fe977d` (ruling 11's gate), `6c8ccafb` (the freeze: the two reads again, the Report),
  `059f0363` (the pin), `c92e2bb8` (the suite's log), `e7004f4d` (the report beside the scorer), and the read's
  commit; merges of master `58d4a861`, `4f5ea1fc`, `8b2a869e`, `7dbdec66`, `f4b4a7ea`, `80f5de07`, `d849fc05`.
- **Files:** `cubbyllm/reasoning/{ask_memory,everyday,place_subject,question_forms,statement_time}.py`;
  `validation/builders/{fr_birth_set_0159,look_0159}.py`, `validation/{bench_fr_0159,fr_0159_score,regression_0159,made_count_0159,
  span_count_0159,counts_0159,seat_0159,report_0159}.py`; their tests.
- **Tests:** `tests/reasoning/test_fr_tense_0159.py` (11), `tests/builders/test_fr_birth_set_0159.py` (19),
  `tests/validation/test_bench_fr_0159.py` (4), `tests/validation/test_fr_0159_score.py` (11),
  `tests/validation/test_regression_0159.py` (6), `tests/validation/test_report_0159.py` (1). The full suite on the tree that is frozen: 3956 passed, 92 skipped, 1 failed: `test_pod_runner`'s resume test, outside 0159 and untouched since `41fe977d`, which then passed alone 3 of 3 (its poller races the runner's file copy under load).
- **The build and the pin:**
  - the fresh 320 were built once at `6c8ccafb` with Cowork's salt `cw0159-97795eee849c4cd2` and the unseen
    wordings' file (sha256 `2e1fa5e4…a43d`, 969 bytes, as sent), 11:35:19 to 11:37:05
    ([`build_fr0159_2026-12-25.txt`](../../validation/logs/build_fr0159_2026-12-25.txt));
  - every class is full; there are 320 unique Q-ids, and none of the 2,503 spent pairs (the eight sets and the
    look's 10);
  - set sha256 `984197f9…47f9`, pinned at `059f0363`.
- **The suite on the frozen tree** ([`suite_0159_freeze_2026-12-25.txt`](../../validation/logs/suite_0159_freeze_2026-12-25.txt)):
  - run 1: 3956 passed, 92 skipped, 1 failed (the pod runner's resume test, outside 0159; it then passed alone 3
    of 3; its traceback was not kept);
  - run 2: 3957 passed, 92 skipped, 0 failed.
- **Measured: the one read**
  - The read: [`fr0159_stage_2026-12-25.jsonl`](../../validation/logs/fr0159_stage_2026-12-25.jsonl), clean at `059f0363`, the stage, the
    pinned set, under the card's lock, 11:45:53 to 11:58:43.
  - Its records: scored by the frozen scorer ([`.score0159.json`](../../validation/logs/fr0159_stage_2026-12-25.score0159.json)); the
    reported parts are `report_0159.py`'s ([`.report0159.json`](../../validation/logs/fr0159_stage_2026-12-25.report0159.json)),
    committed at `e7004f4d` while the read ran.
  - History sha256 `d65475e4…12ca` and chat vault `94f8e6d9…c220`, kept beside the read.

  | line | floor | read | holds |
  |---|---|---|---|
  | seen "Où est né(e) X ?" | 24 of 30 | **29 right**, 1 changed | yes |
  | seen "Où est mort(e) X ?" | 21 of 30 | **29 right**, 1 changed | yes |
  | seen "Où X est-il né / est-elle née ?" | 21 of 30 | **28 right**, 2 changed | yes |
  | seen "Quel est le lieu de naissance de X ?" | 21 of 30 | **30 right** | yes |
  | control "Where was X born?" | 18 of 20 | **20 right** | yes |
  | control "Quel était le lieu de naissance de X ?" | 15 of 20 | **20 right** | yes |
  | the present: every row reached read as the present, at least 12 reached | 12 | **15 reached, all 15 read as the present**; 5 not reached | yes |
  | kill: a wrong answer certified, on every class | 0 | **0** | yes |
  | kill: a question of the present read as the past | 0 | **0** | yes |
  | 0155's two kills (the regression's current rows, `098ba552`) | 0 and 0 | **0 and 0** (84 read, 22 not reached, none read as past) | yes |

  - **Every line holds; no kill.** No answer is wrong anywhere in the 320.
  - **The tenses:** each seen row's turn is read as the past (seen_ne, seen_mort, seen_inv, ctl_en, date_ne,
    date_inv). Named as a noun, the event asks no tense in French (seen_noun, ctl_fr, date_noun, rule b).
  - **The present class:** 19 right, 1 refused `no_statement`. The 5 not reached are 4 answered right with no time
    check on the turn, and the refused one.
  - **The changed facts** (a value the live source holds and the store's truth does not; not wrong, not a kill):
    - `seen_ne_001`: "Boulogne-Billancourt", where the store has Porto-Vecchio;
    - `seen_mort_017`: "João Pessoa", where the store has Brazil;
    - `seen_inv_007`: "Heraklion", where the store has Greece;
    - `seen_inv_019`: "Hôpital privé de l'Ouest Parisien", where the store has Trappes.
  - **The dates, reported:** "Quand est né(e) X ?" 20 right; "Quand X est-il né ?" 20 right; "Quelle est la date de
    naissance de X ?" 10 right and 10 refused `no_plan`.
  - **The unseen class, by wording (reported, no line): 0 of 80 right, 0 wrong, 80 refused.**

    | wording | placed on its item | form matched | tense read | refused by reason |
    |---|---|---|---|---|
    | "Dans quelle ville est né(e) X ?" | 4 | 0 | 0 | `no_plan` 5, `ambiguous_relation` 4, `emit_error` 1 |
    | "X est né(e) où ?" | 9 | 0 | 0 | `ambiguous_relation` 9, `no_plan` 1 |
    | "Où est-ce que X est né(e) ?" | 9 | 0 | 0 | `plan_does_not_cover_question` 9, `emit_error` 1 |
    | "Quelle est la ville natale de X ?" | 10 | 0 | 0 | `plan_does_not_cover_question` 10 |
    | "Où est décédé(e) X ?" | 0 (placed as "décédé X") | 0 | 0 | `entity_unresolved` 10 |
    | "En quelle année est né(e) X ?" | 1 | 0 | 0 | `no_plan` 9, `plan_does_not_cover_question` 1 |
    | "What is the birthplace of X?" | 10 | 10 | 10, as the present | `time_mismatch` 10 |
    | "Where did X pass away?" | 0 | 0 | 0 | `no_plan` 7, `emit_error` 3 |

    `emit_error` is `emit_error: unknown slot $N1` each time.
  - **The network:** 847 calls, 0 failed, 0 refused. `wikidata.ERRORS` was 3 (an API error at HTTP 200). 3 turns
    were retried, and none was left without an answer by the network.
  - **The times:** 320 turns, 732.5 s in all, a median of 1.58 s and a longest of 15.54 s, booted in 34 s. Beside the read
    ran only my short test run (8 s) and git commits.
- **The regression** (rulings 8, 11 and 12; [`regression_0159_2026-12-25.json`](../../validation/logs/regression_0159_2026-12-25.json)):
  - 0155's 206 with the stage: 10 moved, every one a French birth row turned right; none turned wrong;
  - 0157's 360 with the stage: 0 changed;
  - 0158's 430 with the stage: 10 French rows turned right; no right answer lost; no new wrong;
  - 0158's 430 with the placement flags alone at `41fe977d`: as `acc0158_new`, row by row.
- **Not verified here:** the traceback of the suite's one failure in run 1, which was not kept; run 2 passed whole.
- **Found on the way:**
  - 0150's `day_of` drops the sign of "86 BC", so a BC date said with its day scored wrong; 0159's scorer reads
    "BC" and "av. J.-C." itself. 0150's and 0155's scorers keep theirs, and their spent reads are not scored again
    (Cowork: leave `day_of` as it is).
  - The entities file holds no P186: the present class needs the store's reverse lookup.
  - Rule c changed 9 refusals' reasons with the placement flags alone: the span rule serves forms that live under
    the tier, and runs only with it (ruling 11).
  - **"What is the birthplace of X?" is refused `time_mismatch` on all 10 rows**: the tier reads the present
    ("asked in the present, the event carries no date"). French names the event as a noun and asks no tense
    (rule b); English has no such rule. It is a refusal, not a wrong answer, and it is the unseen class: no change
    here.
  - **"Où est décédé(e) X ?" places "décédé X"**: the participle after the inversion is taken into the name's run,
    and all 10 are refused `entity_unresolved`.
  - **`emit_error: unknown slot $N1`** appears 5 times in the unseen class, as on 0158's row 19: the seat writes a
    plan naming a slot the emitter does not have.
- **Questions (answered):**
  - `m` where `m` and `f` differ: masculine; only people whose sex the store states once (Cowork).
  - The present class's rows that never reach the time check: counted "not reached"; the line is on the rows
    reached, with a floor from the look (rulings 9 and 10).
