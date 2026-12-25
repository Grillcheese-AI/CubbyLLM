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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
