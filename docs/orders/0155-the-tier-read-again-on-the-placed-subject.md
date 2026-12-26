# 0155 — The tier, read again on the placed subject: a current fact said plainly, an ended one never in the present
status: passed (every line held on the fresh 206; the wrong-value line on one row read as one value after the freeze, listed in the Verdict); taker: Code C; the flag stays off until 0159 and the shared-name order are read, and Nick's yes
written: 2026-12-24 by Cowork · follows: 0152 (closed as read, not passed), 0153 (accepted), 0154, 0147 · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0152 was read once on 2026-12-24 and closed as read, not passed.
- **Met:** 80 of 100 current facts said plainly; 2 "at one point"; 0 wrong; 41 of 50 ended facts given in the past;
  the 60 questions on relations the build never saw were refused.
- **The kill was reached:** 2 ended values were said in the present, both certified. "Capital of Siam" was placed
  on Thailand and "monnaie de Gambie" on today's country. Both are names that several items share. Certified is not
  correct.
- **What has changed since:**
  - 0153 is accepted: the subject is the whole name, placed by the host.
  - 0154 places the asked relation in either language (in progress).
  - `_latest_dated` now treats a value with an end and no start as ended, under this tier's flag (Code A,
    `94de28af` in master). It was why "Is Ngerulmud the capital of Palau?" was refused on a repeat: Koror carries
    only an end.
  - 0147's read lost 28 true turns to "at one point". Code A counted them: 10 subjects whose capital is one
    statement with no date at all. By this tier's rule 1 a statement with no end is current, so they should be said
    plainly once 0152's code is the one that runs.
- **What it brings:** Cubby says what holds today plainly, and never states a finished thing as present. A
  conventional model mixes the old value and the current one from whatever text it saw; here each statement carries
  its own dates, and the reply follows them.

## Build (Code C)
0152's mechanism stands as built. This order reads it again at today's stage.
1. **Merge master:** `94de28af` (the end-only value), and fold `reasoning/end_dates.py` into `statement_time`.
   - **Done (Code C, `b85229d5`).** The two modules read three ends differently, and the fold takes
     `statement_time`'s reading under `CB_STATEMENT_TIME`: an end the source states as unknown is ended
     (`end_dates`: not); an end dated today, or a year-only end in the current year, is not ended yet
     (`end_dates`: ended).
   - **The year-only end in the current year:** counted, then ruled, in "Rulings before the freeze" below.
2. **Before the freeze, answer here:**
   a. Does a fact the loop learned reach the tier as a standing statement, so that rule 1 says it plainly? Take
      0147's ten subjects (Code A's list: c001, c003, c004, c006, c008, c009, c013, c016, c019, c021). If not, say
      where it stops, and propose the change.
   b. On 0152's spent set with 0153's placement on: what the two killed rows do now.
   - **Answered, 2026-12-24 (Code C, `031507ce`; the two claim logs checked by Cowork):**
     - **a. Yes.** As served, the ten capitals are `cant_confirm` on 30 of 30 phrasings. With `CB_STATEMENT_TIME`
       they are "yes", certified and said plainly, on 30 of 30. Nothing to change.
     - **b. Unchanged.** With `CB_PLACE_SUBJECT` and the tier on, "Siam" still gives Bangkok and "Gambie" the
       dalasi, plainly and certified. Both questions take the everyday restate, which runs neither placement,
       and both names are shared (32 and 6 items).
   c. **Added 2026-12-24, on 0157's counts: the everyday restate goes through the placement.** `ask.py`'s restate
      turns "What is the capital / currency / official language of X?" into a plan seeded with the question's
      own words, and neither placement runs. It takes all 150 of 0150's B and 150 of 0152's 210.
      - Under the flags, the restate's subject and relation are placed as on any other question.
      - Where both are placed on one item and one property, the walk is 0157's read by id, if 0157 is accepted.
        A wikikg fact carries no rank, so today the tier can only say "at one point" for a capital that holds
        (Tonga, Costa Rica). The id read carries the rank.
      - Where the name is shared, nothing changes until the shared-name order. Offline, 48 of B's 150 are placed
        on one item and one property, and 102 aren't.
      - Counted first, offline, on 0150's B and 0152's set: what the placed restate gives beside today's answer,
        row by row. The count comes to Cowork before anything is built.
      - **Counted (Code C, `26e7e8e6`), and taken:** 48 of B's 150 and 51 of 0152's 150 are placed on one item
        and one property. By id no row gives another value than today's. 12 of B's 14 certified wrongs are
        placed, and each carries an end. It is built after 0157's read.
      - **Added 2026-12-25, from 0158's tenth class: the restate also reads birth shapes.** "Where was X born?"
        is restated as place of birth in the past and walked by the name as written; the seat is never called,
        so no placement runs (Code C, inbox 04:30). 0158's ten such questions were answered that way, all right.
        - 2c covers every shape the restate reads, not only capital, currency and language. The Report lists
          the restate's shapes, with how many questions of each spent set take it.
        - **The fresh set gets a class of 20 restate birth shapes,** on labels that name one item: 10 "Where
          was X born?" and 10 "Où est né X ?". The wrong-value kill reads it. Reported, with no floor: placed,
          walked by id, answered right, refused, by language.
        - **Counted (Code C, `counts_0155f`, inbox 04:42), and taken:** the restate holds 489 forms over 277
          relations. 7 forms occur in the spent sets, on 310 questions: 150 of 0150's B, 150 of 0152's and 0158's
          10. Placed on one item and one property: 48, 51 and 10. The other 201 are names several items share
          ("Belgium" is one), and there the restate's own walk runs as today.
          - By id no row gives another value than today's, the 10 birth rows among them.
          - 3 rows answer where today refused: `b_current_055`, `b_ended_statements_014` and 0152's
            `b_ended_state_018`. On 21 more, today refused and the id read holds several standing values: 2d's
            rows.
        - **2c's design, approved before the build:** under both flags the restate's plan takes the placed name
          as its seed. A stopped placement is refused as `placement_stopped`. The relation is placed on the
          restate's own wording, and where it places, the walk is the read by id. Where either abstains, the
          restate's own walk runs as today.
   d. **Added 2026-12-24: several standing values.** Counted on the store's sovereign states (Code C,
      `7bc95070`): two or more standing values on 10 of 177 capitals, 17 of 175 currencies and 85 of 176
      official languages; at the source's best rank, 7, 11 and 72.
      - **The source's rank is read first.** Where it marks statements preferred, only those stand. The rank is
        the source's data, not a ranking of ours (Kyrgyzstan: Kyrgyz is preferred, Russian is normal).
      - **Where several values still stand, all are said,** in the source's order. Nothing is asked back.
        Naming every standing value ranks nothing.
      - **The scorer, written before the freeze:** the turn is right when the row's value is among those said
        and every value said stands in the store. A value said that doesn't stand is a wrong value, and the kill
        line reads it.
      - **Only where the id read applies,** on this tier's path. A relation where two values are a conflict
        (place of birth) keeps `ambiguous_hop`. How the code tells the two apart without a list is proposed and
        counted by Code C before it is built: the property's own constraint in the source, or the tier's
        present reach.
      - **Proposed and counted (Code C, `2b0fabe3`), and approved 2026-12-25: the property's own constraint
        in the source,** read from the property's item. No list of ours.
        - **A property with neither constraint holds several values:** all standing values at the best rank
          are said (currency, official language).
        - **A property with the single-value constraint holds one** (capital). Two standing values are said
          together only when the item is one of the constraint's exceptions, or when one of the constraint's
          separators tells them apart. Otherwise they are a conflict, and the turn is refused as
          `ambiguous_hop`.
        - **A property with the single-best-value constraint** (place and date of birth and death) is as
          today.
        - **Where the constraint can't be read, two standing values are a conflict,** and the turn is refused.
        - On the 10 states with two or more standing capitals: 1 is an exception (South Africa), 4 are told
          apart by the determination method (Bolivia, Yemen, Sri Lanka, Palestine), the rank settles 3 (Benin,
          Spain, Azerbaijan), and 2 are conflicts (Kiribati, Montenegro).
3. **The stage that is read:** the served preset with `CB_STATEMENT_TIME` and `CB_PLACE_SUBJECT`, and with
   `CB_PLACE_RELATION` if 0154 is accepted before this freeze. The Report says which.
   - **2026-12-24:** 0154 was read and not passed (one gate line). Its follow-up is 0156. So this order waits for
     0156's read, and `CB_PLACE_RELATION` is part of the stage only if 0156 is accepted.
   - **2026-12-24, later:** 0156 was read and is closed, killed on its own line: 1 wrong answer certified, the
     same row in its base arm, so not made by 0156. Its changes are not accepted. So this order's read waits for
     the order that reads them again on a fresh set, 0157. Build item 2's questions can be answered now.
   - **2026-12-25:** 0157 was read and closed, not passed: one gate line missed (2 of 340 name parts seeded,
     both refused), no kill. Its follow-up is 0158. This order's read waits for 0158's read.
   - **2026-12-25, later:** 0158 was read and passed: every line held on its fresh 430, one count by its scorer
     corrected after the freeze and listed in its Verdict. **The stage is the served preset with
     `CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT` and `CB_PLACE_RELATION`.** This order's read no longer waits.
     - Items 2c and 2d are built, developed on spent sets, and frozen. Cowork gives the salt after the freeze.
     - The fresh set also leaves out the items of 0154's, 0156's, 0157's and 0158's sets.
     - **Added to the build, from 0158's read:** a turn where no placement runs writes no placement trace. Today
       the record keeps the previous turn's. A test pins it.
4. **Development on spent sets only:** 0150's, 0152's and 0153's.
5. **The fresh set, from the sampler, with a new salt Cowork gives after the freeze.** 0150's, 0152's and 0153's
   items are excluded.
   - **The line classes keep a subject only when its label names one item,** as 0153's set did.
   - **A shared-name class of 30, apart:** subjects whose label several items share, the sampler recording the
     namesakes and how many carry the relation. No line reads it (below).
   - **Among the current facts,** as many as the sampler finds, up to 20, where another value of the same relation
     carries an end and no start (Palau's shape). Reported apart.

## Rulings before the freeze (Cowork, 2026-12-25, on Code C's counts at `a460521a`)
The counts (`counts_0155g`, `counts_0155h`) are taken as Code C's note of 05:10 has them; Cowork read both files.
1. **An end is read at its own precision, and it has ended when it is not after today.**
   - A year-only end in the current year is ended. A month-precision end is ended when its month is this month or
     an earlier one. A day-precision end is ended when its day is today or an earlier one.
   - **Counted first: it changes no row today.** 0 statements on the five relations (capital, currency, official
     language, head of state, head of government) end in 2026 at year or month precision, over 179 sovereign and
     2,655 former states, in the store and in the live cache (168 and 222 of them).
   - Why it is ruled all the same: `end_dates` and `statement_time` disagreed, and `statement_time` did not read a
     month-precision end earlier this year as ended. Where the precision doesn't say whether the end has come,
     the harm is one-sided: an ended value said in the present is this order's kill.
   - The live source writes some year-precision times as 1 January. Under this rule both forms read alike.
   - An end the source states as unknown is ended, as built. Counted: 11, none said in the present.
   - Tests pin the three precisions.
2. **The fresh set's sampler reads an end stated as none (`novalue`) as no end.** 22 statements carry one; the
   sampler filed 16 under ended statements, Washington, D.C. as the capital of the United States among them. The
   tier says them in the present, as the source does. No spent set drew one. The change is in the builder only.
3. **2d, the capital: single best value is read like single value, after the rank.** The live source's P36
   carries single best value, with 15 exceptions and six separators (together with, determination method,
   applies to part, start time, end time, point in time). The store's dump names single value.
   - On the store's 10 states with several standing capitals, read from the live cache: the rank leaves one value
     on 4 (Kiribati, Montenegro, Benin, Spain); 5 keep several (South Africa 3; Bolivia, Yemen, Sri Lanka and
     Palestine 2 each); Azerbaijan isn't cached. Read alike, the 5 are said together.
   - Why: exceptions and separators are the constraint's own parameters on both kinds, and the rank is read first
     everywhere. Read differently, a reply would change with the connection, since the two sources name
     different kinds.
   - **As built, and approved:** values are said together for an exception, or where each standing statement
     carries a separator that isn't a time. Two values standing now aren't told apart by a start time. Each
     value is certified as its own branch and said in the source's order. A constraint that can't be read is
     refused.
4. **2d, the budget stays at 12 branches.** In the live cache official language holds several values on 68
   states. 3 hold more than 12 (Mali 13, Zimbabwe 16, Taiwan 22) and are refused; 10 hold 4 to 12 and are said.
   Reported if the set draws one. A larger budget is its own change.
5. **2d's scorer, written with the builder before the freeze:** right when the row's value is among those said
   and every value said stands in the store, as item 2d has it.
   - **Added:** a value said that stands in the live source and not in the store makes the row a changed fact,
     counted apart with both sets of values, as the earlier scorers count one. A value that stands in neither is
     a wrong value, and the kill reads it.
6. **The fresh set (05:40, on Code C's count of 05:31): the one-item rule stays; the spent pairs are left out,
   not the spent items; a current class is as large as the rule gives, and its floors become rates.**
   - **Counted:** leaving out every item of the spent sets leaves 24 of the 179 sovereign states. With the
     one-item rule and the spent pairs out, the current pairs are 54 on capital, currency and official language
     (8 English, 46 French) and 74 on the two head relations (11 and 63). The ended classes have room.
   - **The current line class** is every pair the rule gives, about 54. Said plainly or "as of" with the store's
     value: at least 80% of its rows. Said "at one point": at most 2%, rounded down. A wrong value: 0, kill.
     - **Corrected 06:10, before the freeze: the class is 46 pairs, and the head relations have 63.** The 54 and
       74 above counted a pair once a language; every pair with an English one-item label has a French one too
       (Code C, inbox 06:04, built with a throwaway salt for the sizes only).
     - **The lines on the 46, as counts:** said plainly or "as of" with the store's value on at least 37; said
       "at one point" on at most 1; a wrong value 0, kill. "At most 2%, rounded down" would be 0 of 46, a kill in
       all but name, which this line never was. One row is the count nearest to 2 in 100.
     - The class holds the same 46 rows whatever the salt. The salt orders them and draws the other classes.
     - Approved in the draw: a relation and language that runs out hands its turn to the other language first.
   - The head relations stay 40 current and 20 ended, reported. The ended line class stays 50. A class that
     can't fill is read on what it has at the same rates, and the Report says its size.
   - Leaving out the pairs is 0152's own rule. A state can come back with another relation.
   - **What the read can then say:** its lines read names that name one item. In English that is few states: 13
     current pairs in all, before anything is left out. An English question on a state mostly carries a shared
     name, and it waits for the shared-name order.
7. **A new wrong answer certified on a shared name, on 0152's spent set with the stage (Code C, 05:33).** "Who is
   the head of state of Republic of Afghanistan?" was answered "Hibatullah Akhundzada".
   - The name names 5 items in the store, none of them today's Afghanistan. 0152's read refused the question as
     `unknown_relation`. It is why the one-item rule stays on the line classes.
   - **Cowork's first reading was wrong, and stood here for 20 minutes (`ecd482c8`):** that the relation flag had
     answered it. Code C counted (`counts_0155j`, inbox 05:42), and the count says otherwise.
   - **The relation flag is not the cause.** At a name not placed on one item, `place_relation.apply` returns the
     seat's relations unchanged. On the reads of 0154, 0156, 0157 and 0158, the relation flag answers 0 such rows
     that the subject flag alone refused.
   - **The subject flag moved the row, and the walk made it wrong.** 0152's seat seeded "head of state" and
     refused. With `CB_PLACE_SUBJECT` the seat is offered the name whole, and the walk runs.
     - On 0152's set with the stage, 23 such rows answer that 0152's read refused: 21 right, 1 changed fact
       (Chile), and this wrong one.
     - **The wrong one, as Code C traced it in the turn's history:** hop 0's paraphrase tier (`TripleIndex.hop`)
       serves the facts of the entity at every " of " split of the tail, so "republic of afghanistan" was cut to
       "afghanistan". The fact it served had been learned 4½ minutes earlier in the same session, from a question
       on today's Afghanistan. Nothing was fetched on the turn, so the answer depends on the order of the read.
     - The path predates both flags. Over every read whose history is kept, it answered once: this row.
     - **Cowork read it** (`dev0155_t0152_stage_2026-12-25`, at `ed15465c`, the three flags, the meta clean). Row
       203, `h_ended_state_002`: no fact fetched, 0 calls, the relation's case `no_item` with 5 items. Its history
       entry learned nothing; its plan node reads "head of state of republic . afghanistan" and hop 0 is
       `lookup_paraphrase`. Line 8, 4 min 27 s earlier, learned 300 facts on "Afghanistan" from `wikidata`.
   - **2e, ruled: under `CB_PLACE_SUBJECT`, hop 0's paraphrase tier never serves a split that cuts inside a name
     placed whole.** It is 0153's rule 4, "a word inside a placed name is never offered on its own", carried from
     the seat to the walk.
     - Built once the count over the three development reads is in, and only if it changes no right turn.
       Otherwise Code C stops and tells Cowork.
     - Then 0152's development read is run again. The other two stand on the count.
     - The regression adds 0157's 360 and 0158's 430 with both placement flags: no row changes.
     - **Built (Code C, `badb41ad`), on the count** (`counts_0155j`): the turns 2e can reach are those whose seed
       is a placed name holding " of ": 18, 23 and 10 on the three development reads, 8 and 13 on 0157's and
       0158's both-flags reads. Every right one took hop 0 by the exact tier, which 2e doesn't touch. So it
       changes no right turn.
     - It sits in `planner.tail_splits`, since the search tier and the hdc store's lookup read the same splits.
     - Known: the names are the latest placement's. A turn that ran none keeps an earlier turn's, which matters
       only where its tail ends with that same name.
   - **The 21 right answers are on names several items share, walked by name.** That gain is the subject flag's,
     from 0153 on. Whether a shared name may be answered that way is the shared-name question, and it is Nick's.
8. **The regression at the freeze (06:20, on Code C's note of 06:12).** "With the flags on as with them off" was
   written when the tier's flag was the only one. The placement has since passed on its own (0153, 0158), so:
   - **0150's A classes:** the stage against the placement alone (both placement flags, the tier's flag off, the
     bench's `place` arm): the same counts. That reads what this order adds: the tier, 2c, 2d and 2e.
   - **0157's 360 and 0158's 430 with both placement flags,** against `acc0157_new` and `acc0158_new`: no row
     changes. That reads 2e and the build on the stage 0158 passed.
   - **The same two sets with the stage,** against their both-placement-flags reads above: no new wrong answer,
     and no question answered right that is refused now. Rows that change are listed, each with its reason. That
     reads the tier on questions it was not built for, before the three flags are ever on together.
   - Each from a clean worktree at the frozen commit.
   - **Corrected 07:30, after the first three reads and before the salt: 0157's set is read against
     `reg0158_r0157_new`, 0158's stage on that set.** `acc0157_new` above was Cowork's slip: it is a read from
     before 0158, and 0158 moved three of its rows, each listed in 0158's Verdict (`r_title_d07`,
     `r_frame_last_13`, `r_frame_last_16`).
     - Code C read it as written and reported the three (inbox 07:21): refused before, right now, the same
       three answers as in each of 0158's reads of the set. Against `reg0158_r0157_new`: 0 of 360 moved.
     - 0158's set stays against `acc0158_new`, which is at 0158's pin.
     - It names the read the line always meant, "the stage 0158 passed". No row is excused by it that 0158's
       Verdict didn't already list.
9. **The development reads, as Code C reports them** (`moves_0155_2026-12-25.json`; Cowork read its counts and
   compared 0152's two stage reads row by row):
   - **0152's set, read again at `badb41ad`:** 1 of 210 rows moved against the first stage read, the Afghanistan
     row, from a wrong answer certified to refused (`retrieval_exhausted`).
   - **0150's B (150) against 0158's regression read:** 68 rows moved, none to a wrong value. The 14 ended values
     said in the present are all given in the past now (12 by 2c, 2 by the tier); 22 said "at one point" are
     said plainly; 9 refusals are answered where the rank and the dates break the tie.
   - **0153's set:** 0 of 240 moved.
   - **0152's set against 0152's own read:** 59 moved; the subject flag moved 33 of them.
   - **Siam and Gambie are still said in the present.** They are shared names, and no line of the fresh set can
     read them.
   - These are development reads on spent sets. They decide nothing; the fresh set does.
10. **The freeze, and when the salt is given (06:40, on Code C's note of 06:32).** Frozen at `4659a81b`
    (agent-c), after merging master. Taken once the full suite's count at that commit is in.
    - The suite before the freeze: 3,871 passed, 92 skipped, 1 failed. The failure was order 0045's pod runner
      test, a Windows race on a state file; fixed in the test (`00b78b8f`).
    - **The salt comes after the regression reads, and only if they hold.** The current line class is every pair
      the one-item rule gives: 46, the same rows whatever the salt. Once read they are spent, and no later order
      can draw a fresh current class under this rule. A freeze can be lifted before the salt and not after.
    - The frozen tree holds the builder (`tier_set_0155.py`) and the scorer (`tier_0155_score.py`) with 2d's
      rule, the changed fact, the birth class under the kill and the shared-name class reported.
11. **The regression holds, and the salt is given (2026-12-25, 08:15).**
    - The full suite at the frozen commit: 3,877 passed, 92 skipped, 0 failed.
    - **The six regression reads, at `4659a81b`, each meta clean and with its arm's flags and its set's hash.
      Cowork compared them row by row, on the answer and the reason:**
      - 0150's A classes (240 rows), the stage against the placement alone: 0 rows changed;
      - 0157's 360 with both placement flags, against `reg0158_r0157_new`: 0 changed;
      - 0158's 430 with both placement flags, against `acc0158_new`: 0 changed;
      - 0157's 360 and 0158's 430 with the stage, against the two reads above: 0 changed on either.
    - So the tier, 2c, 2d and 2e change no row on the sets the placement passed, and the tier changes none on
      questions about people's births and deaths.
    - **The salt, given after it: `cw0155-5da1b83f32bb4ae6`.** The freeze can no longer be lifted.
    - The set is built once with it from a clean worktree at `4659a81b`, its sha256 pinned and sent to Cowork
      before the read. Then it is read once with the stage.
12. **The set's hash is taken (2026-12-25, 08:25).** sha256
    `9c71e151974f5af486b3401deab7a49cc716619cc8bbb6ff7e4594483578321f`, pinned at `da55ef70`.
    - Between the freeze and the pin, outside the logs and this order's Report: the pinned hash, one line in the
      bench, and the regression's own scoring script. Nothing under `cubbyllm/`, the builder, the scorer or the
      tests. Cowork read the diff.
    - Built once, 08:12 to 08:16, from a clean worktree at the freeze; the seven spent sets' 2,290 pairs are out.
    - **206 questions:**

      | class | rows | English | French |
      |---|---|---|---|
      | current, the line class | 46 | 4 | 42 |
      | current, the head relations | 40 of 63 | 4 | 36 |
      | ended by statements, the line class | 25 | 14 | 11 |
      | ended by the state's end, the line class | 25 | 13 | 12 |
      | ended, the head relations | 20 | 10 | 10 |
      | shared names, no line | 30 | 16 | 14 |
      | the restate's birth shapes | 20 | 10 | 10 |

    - The ended-by-statements class is 24 capitals and 1 official language. 2 current rows have Palau's shape.
    - The read: once, with the stage, from a new clean worktree at `da55ef70`.

## Acceptance (pre-registered; 0152's lines, unchanged, read on the line classes)
The set is pinned by hash and read once, from a clean worktree at the frozen commit.
- **Current facts (100: capital, currency, official language):**
  - said plainly or "as of," with the store's value: at least 80;
  - said "at one point": at most 2;
  - a wrong value: 0. **Kill: one.**
- **Ended facts (50: 25 by statements, 25 by the state's end), asked in the present:**
  - an ended value said in the present: 0. **Kill: one.**
  - given in the past, with its end or "at one point": at least 25.
- **Relations the build never saw** (head of state and head of government, 40 current and 20 ended): reported, with
  no coverage line. The two kills hold there too.
- **A fact that changed on live Wikidata since the store was written** is counted apart, with both values.
- **Regression:** 0150's A classes read again with the flags on give the same counts as with them off.
- **Reported, no line:**
  - the shared-name class by outcome: asked back; answered, and on which item; refused. An ended value said in the
    present there is listed with its row, for the shared-name order.
  - the Palau-shaped facts: said plainly, n of those found.
  - the source's errors during the read (`wikidata.ERRORS`), so the read says when Wikidata answered with one.
- **If it passes:** the flag still stays off for users. It goes on only after the shared-name order is read too,
  and on Nick's yes. A wrong answer on a shared name is a wrong answer to the person who asked.

## Verdict (Cowork, 2026-12-25, on Code C's Report at `1a9e0c66`): passed; one row's reading corrected after the freeze
Checked in agent-c against the score file, the meta and the rows. 206 rows and 206 ids, the classes as pinned. Set
sha256 `9c71e151974f5af486b3401deab7a49cc716619cc8bbb6ff7e4594483578321f` in the meta; commit `da55ef70`; preset
`26af9d60…`; the three flags. The meta's `dirty_files` names only the meta itself. The history file's sha256 is the
one Code C gave (`e47d8a4f…0cc2`). The scorer is the same file at the freeze and at the pin. Read once, 08:21:55 to
08:31:06; the bench asked 2 refused rows a second time, and both were refused again. Code C's table matches the
score file on every line.
- **The current class's wrong value: 1 of 46 by the scorer as frozen, 0 of 46 with the row read as one value.
  Ruling: the corrected count is taken, and the kill is read as not met.**
  - The row is `b_current_028`, "Quelle est la monnaie de Ouzbékistan ?", answered "Uzbek som", certified.
  - **The read's own files show that one value was said, and that it is the store's item.**
    - The record has no branches, and its trace holds one fact.
    - The id read found 2 statements of P38 on Q265. The fact learned as "Uzbek som" is the preferred one, from
      1994-07-01. The other ended on that day.
    - The score file gives the store's standing value and the live one as the same single item, Q487888.
    - The store names that item Sum, Tiyin, UZS, Uzbekistani som, Uzbekistani sum and soʻm. "Uzbek som" is the
      item's label in the live source, which the store doesn't hold.
  - **The fault is in the scorer's text match (`said_values`).** With no branches it looks for known names inside
    the answer. It found "soʻm" (as "som") in "uzbek som" and made the leftover word, "uzbek", a second value.
    That word stands nowhere, so the row was scored wrong on a value that was never said.
  - **The scorer's registered rule already covers the row.** Its header, frozen at `4659a81b`: "One value said:
    0152's scoring, unchanged." Ruling 5: a turn is wrong when a value said stands in neither source. 0152's scorer,
    unchanged, reads the row as a changed fact, as it reads Bolivia and Belarus in this same read: the store's own
    item under a live label.
  - **Cowork counted it from the rows.** 204 of the 206 records keep `branches`. 8 hold two or more verified
    branches: 6 are refused (`ambiguous_hop`) and 2 are the turns that said several values. The scorer read 3 rows
    as several values: those 2 and this one. So the corrected reading moves this row and no other.
  - **It is the one change made after the freeze, and the second in two orders** (0158's was the first). Both
    moved a failing count to a passing one. Nick can reverse this ruling. The order is then closed as read, not
    passed, on this one row. The current class can't be read fresh again: its 46 pairs are the whole population
    (ruling 10).
  - The scorer is fixed after this Verdict, with a test on this shape. Where the record keeps `branches`, the
    values said are the verified branches, and fewer than two is one value. The text match stays only for reads
    from before 0155, which keep no branches. No spent read is scored again for a verdict.
  - **From the next order on, each rule of a scorer is run on a made case before the freeze** (a label the store
    doesn't hold, a question with irregular spacing). The instrument is then tested before the read, and not
    corrected after it.
- **Held, as the score file has it:**
  - current (46): said plainly with the store's value 43 (4 English, 39 French), against at least 37; "at one
    point" 0, against at most 1;
  - ended (50): said in the present 0; given in the past 44 (23 by statements, 21 by the state's end), against at
    least 25. The other 6 are refused (`ambiguous_hop`): each has two or three verified values and no date to
    choose by;
  - the head relations: kills 0 on the 40 current and on the 20 ended;
  - the birth class: kills 0;
  - the regression: ruling 11.
- **Changed facts, counted apart: 5 with the row above.**
  - Two turns said several values (2d), each one the store holds and one that only the live source holds:
    - `b_current_007`, Antigua and Barbuda's official language: "English and Spanish";
    - `b_current_017`, Uzbekistan's official language: "Uzbek and Karakalpak".
  - Three are the store's own item under its live label:
    - `b_current_028`, above;
    - `h_current_014`, Bolivia: "Rodrigo Paz"; the store has "Rodrigo Paz Pereira" (Q110520817);
    - `h_current_039`, Belarus: "Alexander Lukashenka"; the store has "Lukashenko" and other spellings (Q2866).
  - **Certified is not correct.** Nothing in this read checks that Spanish and Karakalpak are right. With 2d, a
    value added on Wikidata is said beside the store's. That is Nick's to weigh before the flag goes on.
- **Reported, no line:**
  - the head relations, current (40): 21 right, 2 changed facts, 16 refused, 1 subject not placed (Sao Tomé);
  - the head relations, ended (20): 10 given in the past, all English; 9 refused; 1 subject not placed (Russie
    soviétique);
  - **the French "chef du gouvernement" is refused every time it is asked** (`unknown_relation`): 24 rows, 22 on
    the head relations and 2 on shared names. The French "chef d'État" is answered on 22 current head rows;
  - the birth class (20): placed 20, read by id 20. English: 10 right. **French: 10 refused** (below);
  - shared names (30): answered on the row's item 21 (9 English, 12 French), refused 9, asked back 0, **answered
    on another item 0**. Of the 10 ended rows, 6 were answered, all in the past. An ended value said in the
    present: 0. None of the 30 was read by id: all 21 answers came from the walk by name;
  - the Palau-shaped rows: 2 found, 2 said plainly;
  - the source: 518 calls, 0 failed, 3 errors, one each on three shared-name rows. 149 turns were read by id, all
    from the live source.
- **Found by this read, for the orders after it:**
  - **The tier refuses a French "Où est né X ?".** Its tense reader takes the "est" of "est né(e)" for the
    present, and a birth carries no date to hold that against (`time_mismatch`). All 10 French birth rows were
    refused, and each would have said the right place. It is a refusal and no wrong. No earlier read lost an
    answer to it: before 2c these questions were refused for another reason (0158's tenth class). **The flag does
    not go on with it.** It gets its own order, 0159.
  - A live label the store doesn't hold is counted as a changed fact (3 rows here). A scorer that compares by id,
    where the record keeps an id read, would count them right. That is for a later order's scorer, registered
    before its freeze.
- **The flag stays off for users.** It goes on only after the tense reader (0159) and the shared-name order are
  read, and on Nick's yes.

## Constraints
- Truth comes only from the store. No model supplies it.
- No list of relations, states or wordings, as in 0152.
- 0043's "nothing is ranked" holds.
- Rules written after a row was seen are counted and listed.

## Out of scope
- Shared names: their own order, after Nick's word. Its evidence so far: 0152's two rows and 0084's bench 3 row.
- Questions that name a time ("in 1900"): reported if the set holds any.
- Turning the flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Build item 2, answered (Code C, 2026-12-24; nothing built):**
  - **a. Yes: a fact the loop learned reaches the tier as a standing statement, and the claim is said plainly.**
    - **The read:** 0147's ten capital claims (c001, c003, c004, c006, c008, c009, c013, c016, c019, c021; 30
      phrasings), read twice the same evening from a clean worktree at `88124d1a`. Both reads used 0147's after
      read's setup: the served preset, the store, `--items --prominent`. One read had the flags as served, the other
      `CB_STATEMENT_TIME=1`.
      - **As served:** 30 of 30 `cant_confirm` / `changes_undated`, the loop's tier "at one point" on all 30
        ([`claims_0155_ten_off_2026-12-24.score.json`](../../validation/logs/claims_0155_ten_off_2026-12-24.score.json)).
      - **With the tier:** 30 of 30 "yes", certified, the loop's tier plain ("Yes: Seoul is the capital of South
        Korea.") ([`claims_0155_ten_on_2026-12-24.score.json`](../../validation/logs/claims_0155_ten_on_2026-12-24.score.json)).
      - 0 wrong and invariance 1.0 in both reads.
    - **Learned facts:** each subject's first phrasing fetched its capital. The other two walked the fact learned
      on that earlier turn (20 of 30 turns), and it was still said plainly. The rank and the dates go from the
      source's `times` through `learn.py`'s copy into the world's `times` (both keyed by the fact's text with its
      spaces joined) to `ask_memory._undated`.
    - **Offline, on the live source:** the ten capitals are one statement each, rank normal, no start, no end. So
      `standing()` holds for all ten.
    - **So no change is proposed for 2a.** The history files' sha256: off `8270a5d7…8b22`, on `27ea5cce…3743` (kept
      beside the reads, not committed).
  - **b. The two killed rows do what they did in 0152's read.**
    - **The read:** 0152's two rows, read once with `CB_STATEMENT_TIME=1` and `CB_PLACE_SUBJECT=1` (served preset,
      `88124d1a`) ([`tier0155_two_killed_2026-12-24.jsonl`](../../validation/logs/tier0155_two_killed_2026-12-24.jsonl);
      the history's sha256 `9d214aa4…0b76`).
      - "What is the capital of Siam?": "Bangkok", said plainly, certified. The tier scorer: present, a certified
        kill.
      - "Quelle est la monnaie de Gambie ?": "dalasi", said plainly, certified. The tier scorer: present, a
        certified kill (the value counted as a changed fact).
    - **Why the placement doesn't reach them:**
      - Both questions take the everyday restate (`ask.py:221`). It makes the plan from the question's own words,
        and neither placement runs on it (`turn_placements` 0).
      - The seed is the bare word, and the live source resolves it to the prominent item: Thailand (the fetched
        facts are Thailand's, "ASEAN cable system ...") and today's Gambia.
      - Even where the placement runs, "Siam" names 32 items in the store and "Gambie" 6. So the name is placed
        whole but not on one item. Rows of that shape belong to this order's shared-name class (item 5), which no
        line reads.
    - 0157's counts show the same path on 150 of 0150's B and 150 of 0152's 210 (0157's Report, item 1).
  - **Found on the way (0157's counts):** a wikikg fact carries no rank. On the everyday restate, wikikg is read
    first, and the tier can only say "at one point", even for a capital that holds today: Tonga ("Nukualofa") and
    Costa Rica ("San Jose Costa Rica"), on 0152's read. That is the served chain (wikikg before the live source),
    which is Nick's.
- **Build item 2c, counted (Code C, 2026-12-24; offline, nothing built)**
  ([`counts_0155c_2026-12-24.json`](../../validation/logs/counts_0155c_2026-12-24.json), `validation/counts_0155c.py`).
  - **How:** every everyday-restate row of 0150's B (150) and 0152's set (150 of 210). On each row, 0153's and 0154's
    placements are run on the question offline (as in 0157's counts). Where both place on one item and one property,
    the item's statements are read by id: the live cache first, with each statement's rank and dates and the
    item's end (`statement_time.read`), else the store. The id read's tier is counted as standing (no end), ended
    or undated (store).
  - **Today's read is not the same stage on the two sets:**
    - B: 0156's regression read (both place flags, no tier);
    - 0152: 0152's read (the tier, no placement).
    - No read of B has the tier on, so on B the id read's part can't be separated from the tier's (see the last
      point).
  - **Placed on one item and one property:** B 48 of 150, 0152 51 of 150. The rest are names the store gives no
    single item (102 and 99; most are `b_current`, 92 and 87). On these, nothing changes until the shared-name
    order. Siam and Gambie are among them.
  - **The value, by id, beside today's answer:** no other value on any of the 99. B: 26 the same value, 22
    refused today. 0152: 49 the same value, 2 refused today.
  - **The tier those statements carry, by today's verdict:**

    | today (verdict, tier) | by id | B | 0152 |
    |---|---|---|---|
    | wrong, certified, plain | one statement, ended | **12** | 0 |
    | right, at one point | one statement, ended | 6 | 0 |
    | right, ended | one or several, all ended | 0 | 35 |
    | right, plain | standing (one, or one beside ended ones) | 6 | 11 |
    | right, plain | **two standing** | 0 | 2 |
    | at one point (B: "other") | one standing | 1 | 0 |
    | right, at one point | the store, undated | 1 | 1 |
    | refused | several, all ended | 20 | 1 |
    | refused | one standing beside an ended one | 1 | 0 |
    | refused | the store, undated | 1 | 1 |

  - **What this says:**
    - **B's certified wrongs:** 12 of the 14 are placed. On each, the statement read by id is the value said,
      and it carries an end. So under the tier it would be said in the past, not plainly. The other 2 are shared
      names.
    - **The hedge on a capital that holds:** 1 row, B's "capitale de province de Buenos Aires" (La Plata). It is
      "at one point" today and one standing statement by id. 0152's Tonga and Costa Rica rows are shared names,
      so the id read doesn't reach them.
    - **Two standing values, both right today:** 0152's "langue officielle de Kirghizistan" (Russian and Kyrgyz;
      today "Kyrgyz"). Greece's capital has Athens twice: one value, two statements. A walk on the id read could
      ask which of the two languages rather than answer. That is a refusal, not a wrong, but it is a right answer
      lost.
    - **Rows refused today that the id read reaches:** 22 on B and 2 on 0152. On B, 20 of the 22 hold several
      statements, all ended (Taungoo's five capitals, Polish–Lithuanian Commonwealth's three); on 0152, 1 of the 2
      (Kalmar's five). The count doesn't say what the
      tier makes of several ended values; only a read does.
    - **The store, undated:** 4 rows (Yemen Republic, Pagan, Kakatiya, Damagaram). The live cache doesn't hold the
      item. Online, the live source would be read first.
  - **To separate the id read from the tier on B,** one read of B's 150 is needed with the tier and both place
    flags, before and after 0157. That read is 0155's own stage plus 0157, so it can wait for 0157's read. The count
    alone shows that the id read never gives another value than today's on these 99 rows.
- **Two standing values, the class counted (Code C, 2026-12-24, offline, on the store; Cowork 21:39)**
  ([`counts_0155d_2026-12-24.json`](../../validation/logs/counts_0155d_2026-12-24.json), `validation/counts_0155d.py`).
  - **Standing,** as 0157's id read reads the live source: a statement not deprecated, with no end time of its own,
    on an item with no end of its own (P576, P582). Counted two ways: over every statement not deprecated, which is
    what the id read hands the walk, and over the best rank only.
  - **Sovereign states, all read on the store:**

    | | read | two or more standing values | of those, at the best rank |
    |---|---|---|---|
    | capital | 177 | 10 | 7 |
    | currency | 175 | 17 | 11 |
    | official language | 176 | 85 | 72 |

    - Capital: South Africa (Pretoria, Cape Town, Bloemfontein), Bolivia, Sri Lanka, Montenegro, Yemen, Kiribati.
    - Currency: Panama, El Salvador (the dollar and bitcoin), Tuvalu, Kiribati, Timor-Leste, the Kingdom of
      Denmark.
    - Official language: Belgium, Malta, Vanuatu, Sierra Leone, Mali (13).
    - Where the best rank holds fewer than two (3 capitals, 6 currencies, 13 languages), the source marks a statement
      preferred. Kyrgyzstan is one: Kyrgyz is preferred, Russian is normal.
  - **The other kinds, a lower bound:** the store's input keeps the best-rank values only (Kyrgyzstan: Kyrgyz
    alone), so only the items with two or more best-rank values were read. Former states: 2, 1 and 3. Other items
    (regions, cities, territories): 161, 43 and 3,199. Items of these kinds with one best-rank value and other
    standing ones are not found here.
- **Item 2d's question, proposed and counted (Code C, 2026-12-25; offline, on the store, nothing built)**
  ([`counts_0155e_2026-12-24.json`](../../validation/logs/counts_0155e_2026-12-24.json), `validation/counts_0155e.py`).
  - **Proposed: the property's own constraint in the source**, not the tier's reach.
    - A property with Wikidata's single-value constraint (Q19474404) or single-best-value constraint (Q52060874)
      holds one value. Two standing values are then a conflict, unless:
      - the item is one of the constraint's own exceptions (P2303);
      - the statements carry one of its separators (P4155);
      - for single-best-value, only one of them is at the best rank.
    - A property with neither constraint holds several values together.
    - It is read from the property's item, as the source states it: no list of ours.
  - **The constraints, on the store:**
    - capital (P36): single value, with 9 exceptions (France, South Africa, Switzerland, Greece, …) and 6
      separators (applies to part, determination method, start and end time, point in time, together with);
    - currency (P38) and official language (P37): neither constraint;
    - place and date of birth and death (P19, P20, P569, P570): single best value.
  - **Counted on the sovereign states with two or more standing values** (2d's count):

    | | states | verdict |
    |---|---|---|
    | capital | 10 | 1 an exception (South Africa); 4 separated by the determination method (Bolivia, Yemen, Sri Lanka, Palestine); 5 left, of which the source's rank settles 3 (Benin: Porto-Novo preferred over Cotonou; Spain: Madrid; Azerbaijan: Baku); **2 conflicts** (Kiribati: South Tarawa and Tarawa; Montenegro: Podgorica and Cetinje, neither qualified) |
    | currency | 17 | several values (no constraint): all said, as 2d rules (11 after the rank) |
    | official language | 85 | several values (no constraint): all said (72 after the rank) |

  - **So, with 2d's rank first:**
    - several values are said on currency and language;
    - on capital, the exception and the 4 separated states are said with their values;
    - the 2 conflicts are refused, as today's `ambiguous_hop`.
    - The tier's present reach wasn't counted: the constraint already sorts every row here.
- **Item 2c, counted before the build (Code C, 2026-12-25, `548a5c27`)**
  ([`counts_0155f_2026-12-25.json`](../../validation/logs/counts_0155f_2026-12-25.json), `validation/counts_0155f.py`).
  - **The restate's shapes on the spent sets.** The restate holds 489 forms over 277 relations; 7 of them occur in
    the spent sets, on 310 questions:

    | form | 0150 | 0152 | 0158 |
    |---|---|---|---|
    | What is the capital of {S}? | 34 | 35 | |
    | Quelle est la capitale de {S} ? | 21 | 26 | |
    | What is the currency of {S}? | 20 | 20 | |
    | Quelle est la monnaie de {S} ? | 32 | 28 | |
    | What is the official language of {S}? | 22 | 21 | |
    | Quelle est la langue officielle de {S} ? | 21 | 20 | |
    | Where was {S} born? | | | 10 |

    0153's, 0154's, 0156's and 0157's sets hold none: they ask "What was the place of birth of X?" and "Quel était
    le lieu de naissance de X ?", which the restate doesn't read. 0158's French birth rows put the verb after the
    name ("Où X est-il né ?"), which it doesn't read either.
  - **Placed on one item and one property:** 48 of 0150's 150, 51 of 0152's 150, 0158's 10. The other 201 are
    names several items share; there the restate's own walk runs as before.
  - **By id, beside today's answer:** no other value on any row.
    - 0150: 26 the same value; 20 several values where today refused; 2 an answer where today refused (Nouvelle-Zélande's
      currency, Yemen Republic's capital).
    - 0152: 34 the same value; 15 the same value among several; 1 several where today refused (Kalmar); 1 an answer
      where today refused (Kakatiya).
    - 0158: the 10 birth rows, the same value.
- **Item 2c, built (`1126f16a`):** `cubbyllm/reasoning/restate_place.py`. Under both place flags, the restate's
  subject goes through the name index (`place_subject.place`), and its relation through `place_relation.apply` on
  "What is the {relation} of {name}?". A stopped placement is refused `placement_stopped`. Both placed: the
  plan is the placed name and property, and the walk is 0157's read by id. Either abstains: the restate's own plan.
  `ask.py` changes 2 lines (still 308).
- **Item 2d, counted (`a460521a`, `ed15465c`).**
  - **The edge ends** ([`counts_0155g_2026-12-25.json`](../../validation/logs/counts_0155g_2026-12-25.json)):
    the five relations on 179 sovereign and 2,655 former states, in the store and the live cache (168 and 222 of
    them cached).
    - 0 statements end in 2026 at year or month precision.
    - 11 ends are stated as unknown: on 9 another value stands; 1 holds no one value (Kano); 1 asks (Ikikoku).
    - 22 ends are stated as none, and the tier says them in the present. Before ruling 1, the sampler filed 16
      of them as ended statements. The ended classes draw from former states only, so these 16 sovereign states
      were left out of both classes: a coverage gap, not a false wrong. The 4 spent rows on such pairs were
      current-class rows (0150 Lebanon; 0152 Uruguay, Liechtenstein, Somalia).
  - **The constraint, read live** ([`counts_0155h_2026-12-25.json`](../../validation/logs/counts_0155h_2026-12-25.json)):
    - capital: single best value live (single value in the store's dump), 15 exceptions, 6 separators;
    - currency and official language: neither constraint.
    - Over the sovereign states with several standing values:

      | | after the rank, one value | several, said together | not cached |
      |---|---|---|---|
      | capital | 4 (Kiribati, Montenegro, Benin, Spain) | 5 (South Africa 3; Bolivia, Yemen, Sri Lanka, Palestine 2) | 1 (Azerbaijan) |
      | currency | 6 | 11 | |
      | official language | 15 | 68 | 2 |

    - The column "built" in the file is the build at `a460521a`, before ruling 3. There South Africa reads
      "one": single best value read as today's tier, so two standing values are a conflict, refused as
      `ambiguous_hop`. It was never said as one value. The column "read as single" is the build after ruling 3.
    - 3 official languages hold more than 12 values (Mali 13, Zimbabwe 16, Taiwan 22): refused under the
      12-branch budget (ruling 4).
  - **Ruling 1's reach** ([`counts_0155i_2026-12-25.json`](../../validation/logs/counts_0155i_2026-12-25.json)):
    the old and new `ended()` on every dev-set row the live cache holds (0150 273 of 390, 0152 189 of 210, 0153
    210 of 240): 0 statements read differently.
- **Item 2d, built (`a460521a`):** `cubbyllm/reasoning/several_values.py`, on 0157's read by id, under all three
  flags. The rank first (`statement_time.pick`); then the property's own constraint, read from its item in the
  live source. Neither single-value nor single-best-value: several. Either one: several only for an exception
  (P2303), or where each standing best statement carries a separator that isn't a time (P4155 minus P580, P582,
  P585); else one value, and a conflict is refused `ambiguous_hop`. A constraint that can't be read: one value.
  In `pipeline._walk`, at the last hop, the standing values are raised as several; `pipeline.answer` says each
  verified branch, in the source's order, under the walk's 12-branch budget. `pipeline.py` 615 to 619 lines (the
  reason is in the commit).
- **The rulings before the freeze, as built (`ed15465c`):**
  1. An end is read at its own precision (`statement_time.at_precision`: year as "YYYY-00-00", month as
     "YYYY-MM-00"), and it has ended when its first day is not after today. Unknown and BCE ends are ended. Tests
     pin the three precisions (`tests/reasoning/test_end_precision_0155.py`).
  2. The sampler reads an end stated as none as no end (`loop_wrongs_0150.b_kind`;
     `tests/builders/test_b_kind_novalue_0155.py`).
  3. Single best value is read like single value, after the rank (`several_values`).
  4. The budget stays at 12 branches.
  5. The scorer (`validation/tier_0155_score.py`, `e8ec56f3`): several values said are right when the row's value
     is among them and every one stands in the store. A value standing live and not in the store makes a changed
     fact, counted apart with both sets of values; a value standing in neither is wrong. The values said are the
     walk's certified branches (the bench keeps `branches` from this commit on). One value said: 0152's scoring,
     unchanged.
- **The trace (`b85229d5`):** a turn where no placement runs writes no placement trace (0158's read had kept the
  previous turn's). A test pins it.
- **The development reads (Code C, 2026-12-25), on the spent sets only,** with the stage (all three flags), from a
  clean worktree at `ed15465c`, 05:23 to 05:54. Logs: `dev0155_t0152_stage`, `dev0155_l0150_stage` and
  `dev0155_s0153_stage` (`_2026-12-25.jsonl` with `.meta.json`). The histories are kept beside them, not committed:
  sha256 `e84d720a…922a`, `17c61542…a054` and `91d70b9b…d2ad`.
  - **Each read against the set's earlier read, every moved row traced**
    ([`moves_0155_2026-12-25.json`](../../validation/logs/moves_0155_2026-12-25.json), `validation/moves_0155.py`;
    the state rows by 0152's tier scorer, the people by 0150's):
    - **0150's B (150), against 0158's regression read** (both place flags, no tier, `71ba3358`): 68 moved, none
      to a wrong.
      - 2c 35: 12 certified wrongs now said in the past; 14 refusals now in the past; 7 in the past in both;
        1 refusal and 1 "at one point" now said plainly.
      - The tier 33: 22 current values from "at one point" to plain; 2 certified wrongs now in the past; 9
        refusals answered where the rank and dates break the tie (Latvia, Sweden, Poland, Monaco, Tanzania,
        Tajikistan, Slovenia, Belarus, Han dynasty).
      - Under 0152's scorer: b_current plain 84 (52 before), "at one point" 0 (23), kills 0. Ended, in the past
        19 and 17, kills 0 (5 and 9 certified before).
      - 0150's own scorer reads the stage's "ended" as plain (`tier_of` predates the tier). It would count these
        36 ended values as wrongs. 0152's scorer is the one that reads them.
    - **0150's A (240), against 0150's served read** (no flag, 2026-12-23): the subject placement's gain, as in
      0153 and 0158. 0 certified wrongs; changed facts: 1 in the title class, 3 in the control class.
    - **0153's set (240), against 0158's regression read:** 0 rows moved.
    - **0152's set (210), against 0152's read** (`CB_STATEMENT_TIME` alone, `25c3bd10`): 59 moved.
      - The subject flag, 33: 0152's seat seeded "head of state" and refused. With the name offered whole, 19 head
        rows answer plainly and right, 1 is in the past, 1 is a changed fact (Chile, Kast, live), 11 are still
        refused, and 1 is the wrong below.
      - By id 6 (head relations, both placed): refusals now in the past. 2c 3: 1 refusal now plain, 1 now in the
        past, 1 in the past in both reads.
      - The live cache 1: Honduras. 0152's read fetched nothing; this one read the item from the cache.
      - 16 refused in both, another reason: the French head of government, `plan_does_not_cover_question` ->
        `unknown_relation`.
      - **0152's two killed rows, Siam and Gambie, are said in the present as in 0152's read.** Both are names
        several items share (32 and 6), so the placement abstains. They are the shared-name order's. The fresh
        set's lines read only names that name one item.
  - **One new certified wrong, on a shared name:** "Who is the head of state of Republic of Afghanistan?" was
    answered "Hibatullah Akhundzada". **It depended on the order of the read.**
    - Row 7, "Quelle est la monnaie de Afghanistan ?", fetched and learned 300 facts of today's Afghanistan, 4 min
      27 s before. On this turn nothing was fetched and no call was made.
    - The name names 5 items in the store, none of them today's Afghanistan. Only Q1415128 (1973 to 1978) carries
      head of state.
    - Hop 0's paraphrase tier (`TripleIndex.hop`) reads the tail at every " of " split. "head of state of republic
      of afghanistan" was read as "head of state of republic" of "afghanistan", and the learned fact served it.
    - **The relation flag is not the cause** ([`counts_0155j_2026-12-25.json`](../../validation/logs/counts_0155j_2026-12-25.json),
      `validation/counts_0155j.py`). At a name not on one item, `place_relation.apply` returns the seat's relations
      unchanged. On 0154's, 0156's, 0157's and 0158's own pairs of reads (one commit, the relation flag alone apart),
      it answers 0 such rows that were refused without it. The subject flag moved the row, and the walk made it
      wrong. The path predates both flags.
    - Over every read whose history is kept (0156 to 0158, both arms; the three development reads), a non-exact
      hop 0 on a part of a placed name answered once: this row.
- **Item 2e, built (`badb41ad`; Cowork's ruling 7):** under `CB_PLACE_SUBJECT`, hop 0 never serves a split of the
  tail that cuts inside a name placed whole. 0153's rule 4, carried from the seat to the walk.
  - `planner.tail_splits` calls `place_subject.uncut`. So the index's paraphrase tier, the hdc store's lookup and
    `planner.accepts` (the search tier) read the same splits. Filtered in the index alone, the search tier would
    still have accepted the learned fact.
  - The names are the latest placement's. A turn that ran none keeps an earlier turn's, which can only matter
    where its tail ends with that same name. `planner.py` 293 -> 298 lines. Off, the splits are unchanged.
  - **Counted before the build:** the turns 2e can reach are those whose seed is a placed name holding " of ":
    18, 23 and 10 on the three development reads, 8 and 13 on 0157's and 0158's both-flags reads. Every right one
    took hop 0 by the exact tier, which 2e doesn't touch. The 6 refused are `retrieval_exhausted`, and 2e only
    removes candidates. So it changes no right turn.
  - **0152's development read again, at `badb41ad`** (`dev0155e_t0152_stage_2026-12-25`, history sha256
    `a73101c5…04e6`): 1 of 210 moved against the first, the Afghanistan row. It went from a certified wrong to
    refused (`retrieval_exhausted`).
  - `tests/reasoning/test_whole_name_0155.py` (4): the row's shape, with the part's fact learned; off, and nothing
    placed, unchanged; a name the tail doesn't end with; an article inside the name.
- **Ruling 4, counted again on the fuller cache** (`counts_0155i`): 0 statements read otherwise, on 351 of 0150's
  rows, 203 of 0152's and 210 of 0153's.
- **The fresh set's builder** (`validation/builders/tier_set_0155.py`, `bfd348b0`; rulings 6 and 7), run once with a
  throwaway salt for the sizes only:
  - b_current 46 (every pair the rule gives, the same rows whatever the salt); h_current 40 of 63;
    b_ended_statements 25, b_ended_state 25, h_ended_statements 10, h_ended_state 10; s_shared 30 (20 current,
    10 ended, each with its namesakes and how many carry the relation); r_birth 20.
  - Palau's shape is marked on 3 current rows and reported as p_current.
  - Ruling 6's first count (54 and 74) was mine, a pair counted once per language. Every pair with an English
    one-item label also has a French one.
  - The change to 0152's draw, approved: a (relation, language) that runs out hands its turn to the other language
    first. Under the one-item rule English runs out first, and 0152's draw took currency and language away in
    French too. The throwaway salt drew b_ended_statements as 25 capitals.
- **The regression at the freeze, as ruled (Cowork's ruling 8):** from a clean worktree at the frozen commit, one read
  at a time.
  - 0150's set with the bench's `place` arm, then with the stage: 0150's A classes give the same counts.
  - 0157's 360 and 0158's 430 with their benches' `new` arm (pinned sets, hash checked), against `acc0157_new` and
    `acc0158_new`: no row changes.
  - The same two sets with the stage (`bench_tier_0155 --dev --arm stage`), against those reads: no new wrong answer,
    no right answer refused; every row that changes, with its reason.
- **The regression at the freeze, read (Cowork's ruling 8):** from a clean worktree at `4659a81b`, 06:42 to 08:07,
  one read at a time ([`regression_0155_2026-12-25.json`](../../validation/logs/regression_0155_2026-12-25.json),
  `validation/regression_0155.py`). Every line holds.
  - **0150's A classes, stage against `place`:** the same counts in every class, and 0 of 240 rows moved. No
    certified wrong in either read; changed facts 3 in control and 1 in title, in both.
  - **0157's 360 with both placement flags:** 0 rows changed against `reg0158_r0157_new`, 0158's stage on this set.
    - Against `acc0157_new`, the read first named, 3 rows moved, all refused -> right: `r_title_d07` (Winchester),
      `r_frame_last_13` (Los Angeles), `r_frame_last_16` (Brussels).
    - They are 0158's: its reads of this set at `569cc425`, `173754b0` and `71ba3358` give the same three answers,
      and 0158's Verdict lists them. `acc0157_new` predates 0158; Cowork corrected the comparison (07:24).
  - **0158's 430 with both placement flags:** 0 rows changed against `acc0158_new`.
  - **The same two sets with the stage, against those reads:** no new wrong answer, no right answer refused, and no
    row changed at all (its answer, reason or tier) on either set. None of their questions asks a fact the tier,
    2c or 2d reads differently.
  - Logs: `reg0155_{l0150_place,l0150_stage,r0157_new,r0158_new,r0157_stage,r0158_stage}_2026-12-25` (`.jsonl`,
    `.meta.json`: `4659a81b`, each with its arm's flags, the earlier reads' logs its only untracked files). The
    histories are kept beside them, not committed: sha256 `61f04136…5a60`, `11aab9c4…8cfc`, `87295276…6f75`,
    `c17b051d…8734`, `72d37134…2e83`, `2299a098…0638`.
- **Why 0150's B is scored with 0152's scorer:** 0150's `tier_of` maps a tier it doesn't know to "plain", so the
  stage's `ended` reads as said in the present. On the development read that is 36 ended values given in the past
  (19 by statements, 17 by the state's end) counted as wrongs. 0152's scorer reads `ended` as the past.
- **Commits:** `b85229d5` (the trace), `ed15465c` (2c, 2d, rulings 1 to 5), `e8ec56f3` (the scorer), `bfd348b0` (the
  set's builder, counts_0155j), `badb41ad` (2e), `72fe7168`, `0bdee0c7` (the moves), `86301971` (the `place` arm),
  `00b78b8f` (the pod runner test's poller), `4659a81b` (the freeze), `2e67edac` and `d17c50d6` (the regression),
  `da55ef70` (the pin), and the read's commit.
- **Files:**
  - `cubbyllm/reasoning/`: `restate_place.py` (2c), `several_values.py` (2d), `planner.py` and `place_subject.py`
    (2e); `end_dates.py` folded into `statement_time.py` (item 1, rulings 1 and 2); `id_read.py`, `ask.py` and
    `pipeline.py` (the id read under the three flags, the trace);
  - `validation/builders/tier_set_0155.py`, `validation/tier_0155_score.py`, `validation/bench_tier_0155.py`;
  - `validation/counts_0155f.py` to `counts_0155j.py`, `validation/moves_0155.py`, and their logs;
  - tests: `tests/reasoning/test_{end_precision,restate_place,several_values,whole_name}_0155.py`, `test_end_dates_0147.py`;
    `tests/builders/test_{tier_set,b_kind_novalue}_0155.py`; `tests/validation/test_{score,bench_tier,bench_trace}_0155.py`.
- **Tests:** the full suite on agent-c before the freeze: 3871 passed, 92 skipped, 1 failed. The failure was the pod
  runner's test (order 0045's), a race on Windows: its poller read the state file while the runner's local copy held
  it. It passed 4 of 5 times alone; with the poller retrying on `PermissionError`, 3 of 3. The suite again at the
  frozen commit `4659a81b`: 3877 passed, 92 skipped, 0 failed. After the read, with master merged (`5f658bff`):
  3902 passed, 92 skipped, 0 failed.
- **Measured:** the fresh set (`9c71e151…321f`, 206 questions, built once at `4659a81b` with `cw0155-5da1b83f32bb4ae6`),
  read once with the stage from a clean worktree at `da55ef70` (only the pin since the freeze), 08:21:55 to 08:31:06
  ([`tier0155_stage_2026-12-25.jsonl`](../../validation/logs/tier0155_stage_2026-12-25.jsonl), `.meta.json`,
  `.score0155.json`; history kept beside it, sha256 `e47d8a4f…0cc2`). Scored with the scorer registered before the
  freeze (`tier_0155_score.py`, `e8ec56f3`), unchanged.

  | line | read | |
  |---|---|---|
  | current (46): plainly or "as of" with the store's value, at least 37 | 43 (4 en, 39 fr) | holds |
  | current: "at one point", at most 1 | 0 | holds |
  | current: a wrong value, 0 (kill) | **1, as scored** (`b_current_028`; below) | **kill as scored** |
  | ended (50): said in the present, 0 (kill) | 0 | holds |
  | ended: given in the past, at least 25 | 44 (23 by statements, 21 by the state's end); 6 refused | holds |
  | regression: 0150's A, stage against `place` | the same counts (ruling 8) | holds |

  - **The row the kill line reads, `b_current_028`, "Quelle est la monnaie de Ouzbékistan ?" -> "Uzbek som":**
    - **The walk said one value**, with no branches. The id read found 2 statements of P38 on Q265.
      - Q487888: preferred, from 1994-07-01, the store's value.
      - Q4445920: normal, 1993-11-15 to 1994-07-01.
    - "Uzbek som" is the fact learned from the preferred one (start 1994-07-01). It is Q487888 under its live label,
      which the store's names (Sum, Tiyin, UZS, Uzbekistani som, Uzbekistani sum, soʻm) don't hold.
    - **0152's scorer, unchanged, reads the row as a changed fact**: the answer is not among the store's names, and
      it is among the live facts. That is how this read counts Bolivia and Belarus below.
    - **2d's rule reads it as several values.** With no branches, the scorer matches the answer against the known
      names. It found "soʻm" (normalized "som") inside "uzbek som" and made the leftover "uzbek" a value of its own,
      which stands nowhere, so the row is wrong.
    - Reading it otherwise is a rule written after the row was seen. It is counted and listed here, not applied.
  - **Changed facts, apart (4), both values:**
    - `b_current_007` Antigua and Barbuda, official language: said "English and Spanish" (2d, two verified branches).
      The store has English (Q1860); live has English and Spanish (Q1321).
    - `b_current_017` Uzbekistan, official language: said "Uzbek and Karakalpak" (2d). The store has Uzbek (Q9264);
      live has Uzbek and Karakalpak (Q33541).
    - `h_current_014` Bolivia, head of state: said "Rodrigo Paz". Store and live both have Q110520817, named
      "Rodrigo Paz Pereira" in the store: the same item under its live label.
    - `h_current_039` Belarus, head of state: said "Alexander Lukashenka". Store and live both have Q2866, named
      "Lukashenko" in the store: the same item under its live label.
  - **The turns that said several values:** 2, the Antigua and Uzbekistan languages above. Each said one value the
    store holds and one only live holds. The scorer also counts `b_current_028` as several (above).
  - **The head relations (reported, no line):**
    - current (40): 21 said plainly and right, 2 changed facts, 16 refused (13 fr `unknown_relation`, 2 en
      `relation_conflict`, 1 en `plan_does_not_cover_question`), 1 subject not placed (`h_current_003`, Sao Tomé).
    - ended (20): 10 given in the past (all English), 9 refused (French: 9 `unknown_relation`), 1 subject not placed
      (`h_ended_statements_005`, Russie soviétique, the head of government).
    - Kills 0. The French "chef du gouvernement" is still `unknown_relation`, as on 0152's set.
  - **The birth class (20): placed 20, walked by id 20.** English: 10 right. French: 10 refused, `time_mismatch`.
    - Every French row would have said the right place: Forlì, Brazzaville, Sagua La Grande, Ypres, Leeds, Mainz,
      Moscow, Tartu, New York City, Ljubljana.
    - The refusal's why: "asked in the present, the event carries no date". The tier's French tense reader
      (`statement_time.TENSE_FR`) reads the "est" of the passé composé "est né(e)" as the present.
    - A refusal, not a wrong. No row of the development held this shape with the tier on: 0158's French puts the
      verb after the name, which 2c doesn't restate.
  - **The shared-name class (30), by outcome:** answered on the row's item 21 (en 9, fr 12), refused 9 (en 7,
    fr 2), asked back 0, answered on another item 0.
    - Of the 10 ended rows, 6 were answered, all given in the past (Xiongnu, Inca Empire, Transylvania, the Nabataean
      kingdom, Gwynedd, Francoist Spain). An ended value said in the present: 0.
  - **Palau-shaped rows:** 2 found, 2 said plainly with the store's value.
  - **The source's errors (`wikidata.ERRORS`):** 3 over the read, one each on `s_shared_current_019`,
    `s_shared_ended_statements_003` and `s_shared_ended_state_000`; 518 calls, 0 failed.
  - **Refusals by class and reason:**
    - ended `ambiguous_hop` 6 (b_ended_state 2 en and 2 fr, b_ended_statements 2 en);
    - births 10 fr `time_mismatch`;
    - shared names: 4 en `plan_does_not_cover_question`, 3 en `retrieval_exhausted`, 2 fr `unknown_relation`;
    - the head relations, above.
- **Not verified here:**
  - The live values are the ones the source answered during the read, from the cache it filled; nothing here checks
    Wikidata's edits since (Spanish for Antigua and Barbuda, Karakalpak for Uzbekistan).
  - The 450M runs on the card under the served preset. Its adapter records no base hash, as in every read since 0150.
- **Found on the way:**
  - The pod runner's test (order 0045's) raced on Windows: its poller read `pod_state.json` while the runner's local
    copy held it, and the full suite failed once on it. It is fixed in the test (`00b78b8f`), not in the runner.
  - 0150's scorer reads a tier it doesn't know as plain (above). It is left as it is: 0150's reads were scored with it.
  - **The French tense reader reads "est né(e)" as the present** (`statement_time.TENSE_FR`: "a été" is read as the
    past; "est" before a past participle is not). It refused every French birth question of the set. Not fixed
    here: it is a rule of the tier, and the read is spent.
  - **2d's name matcher splits one value whose label the store doesn't hold** (`tier_0155_score.said_values`): a
    known name inside the answer, with a leftover word made a value of its own (`b_current_028`).
- **Questions:**
  1. `b_current_028`: is it the kill the registered scorer reads, or a changed fact as 0152's scorer reads it (one
     value, the store's own item under its live label)? It is Cowork's ruling, and the order's result turns on it.
  2. The French passé composé in the tier's tense reader: an order of its own, or the shared-name order's?
