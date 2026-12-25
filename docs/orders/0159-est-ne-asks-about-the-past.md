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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
