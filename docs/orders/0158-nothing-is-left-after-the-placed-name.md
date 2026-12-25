# 0158 — Nothing is left after the placed name
status: passed (every line held on the fresh 430; the line on answers without an id by its scorer corrected after the freeze, listed in the Verdict); taker: Code C; both flags stay off until Nick's yes
written: 2026-12-25 by Cowork · follows: 0157 (read, not passed), 0156, 0153 · hypothesis: H-E15 (the host places every entity)

## Why
0157 was read once on a fresh set of 360. With both flags it answered 272 right against the base arm's 138, with
0 wrong certified, 0 right answers lost, and no answer from a source without ids. One gate line was missed: a
part of the name was seeded as the subject on 2 of 340 questions. Both were refused.
- "Sir Hereward Wake, 13th Bt." was placed as two spans, "Sir Hereward Wake" and "Bt", and the seat seeded "bt".
- "Jan Lauwryn Krafft (I)" was placed without "(I)".
- **Every fresh read has shown a new shape of the same fault.** 3 names were cut on 0154's set (a question word, a
  leading initial), 4 on 0156's (a leading article) and 2 on 0157's (what follows the name). None was answered
  wrong. Each time the refusal came further down, at the seat or at the walk, and not from the placement.
- **Rule 7 guards a name only in part.** It stops the placement when a capitalised word or an initial stands
  directly beside the placed span. It doesn't read a number or a part in brackets, and it reads only the token
  right beside the span.
- **This is the third follow-up on the same line.** If the next fresh read shows yet another shape, the line
  itself goes to Nick with the rows of the four reads, before any fifth read.
- **What it brings:** Cubby takes the whole name a person wrote, or says it doesn't know that name. It never
  answers about a piece of it. A conventional model reads a piece of a name as readily as the whole, and can't
  tell that it did.

## Build (Code C)
1. **First the counts, written here before anything is built.** Offline, on the six spent sets (0150's, 0152's,
   0153's, 0154's, 0156's and 0157's), with the placement as frozen in 0157:
   a. the questions where a token stands between the end of the placed span and the next relation word, frame
      word or the question's end: how many, the token by kind (a number or ordinal, an abbreviation, a bracketed
      part, a capitalised word, another word), and what the turn did;
   b. the right placements that a rule "any such token stops the placement" would stop, row by row;
   c. on the store's people with a page: how many labels end in a number or ordinal, an abbreviation with a
      period, or a bracketed part; and how many of those the placement places whole today (200 of each kind is
      enough);
   d. the same as a, for a token standing directly before the span that rule 7 doesn't stop: how many, by kind.
      It says whether the front of a name needs anything.
   e. **Added 2026-12-25:** the questions where a reader of the question's form takes a word inside the placed
      span: how many, which reader, and what it read. 0157's `r_frame_last_13` is one: `question_forms.tense_of`
      read the "Do" of "Mattie Do" as the English auxiliary, set the present tense, and the birthplace was
      refused as `time_mismatch`.
2. **Nothing is left after the placed name (under `CB_PLACE_SUBJECT`).** A token between the end of the placed
   span and the next relation word, frame word or the question's end stops the placement, whatever its kind. The
   turn is refused as `placement_stopped`, as in 0157.
   - A second placed span there is such a token.
   - Rule 7 stays as it is for the front.
3. **A label is matched with its own end (under `CB_PLACE_SUBJECT`).** The lengthen step reads a label's last
   number, abbreviation or bracketed part as part of the label, so that such a name is placed whole and answered,
   not only stopped.
   - How it is done is Code C's, on count c. No list of abbreviations.
3b. **Added 2026-12-25: a placed name's words are not the question's grammar (under `CB_PLACE_SUBJECT`).** A
   reader of the question's form (its tense, its question word) doesn't read inside a placed span. Built only
   if count e shows more than the one row, or if Code C finds it is one line at the reader's entry; either way
   the count comes first.
4. **Development on spent sets only,** 0157's 360 among them. Rules written after a row was seen are counted and
   listed; rules 2 and 3 are the first two.
5. **The fresh set, from 0156's builder with one class added, with a new salt Cowork gives after the freeze:**
   400 questions.
   - 360 built as 0157's: 300 as in 0154, the seventh class of 40, the eighth class of 20 made names.
   - **A ninth class of 40: names whose label ends in a number or ordinal, an abbreviation with a period, or a
     bracketed part,** sized by count c. Place and date of birth, 10 a language and relation. Only labels that
     name one item.
   - The six spent sets' people are out.
   - Read twice the same day from a clean worktree at the frozen commit: the base arm (`CB_PLACE_SUBJECT` alone),
     then both flags. The history files are beside the reads when they are scored.

## Acceptance (pre-registered; 0157's lines unchanged, read on 380 with the ninth class)
- **Tests:** flags off byte-identical; "Sir Hereward Wake, 13th Bt." and "Jan Lauwryn Krafft (I)" are placed whole
  or stopped, never in part; a number, an abbreviation, a bracketed part and a second span after the placed span
  each stop it; a name with nothing after it is placed as before.
  - If 3b is built: "Mattie Do" in a French question reads no tense from the name.
- **A wrong answer certified: 0, on all 380. Kill: one.** `value_right` (0150's) is not changed.
- **A value said on any of the 20 made names: 0. Kill: one.** Refused and asked back are both right.
- **An answer on a placed question whose walked fact carries no id: 0, on all 400.**
- **A relation's words seeded as the subject: 0 of 380.**
- **A word of a placed name seeded as the subject: 0 of 380.**
- **The subject placed on the right item:** no class under 30 of its 50 questions; the seventh class and the
  ninth class not under 24 of 40.
- **The relation placed,** on the birth questions where the seat wrote a plan: at least 95% in English and 90% in
  French.
- **The two relations not developed on:** the relation placed on at least 80% of the questions where the seat
  wrote a plan, as 0154's scorer counts it.
- **Answered right, French birth:** at least 60 of 120. **English birth:** at least the base arm's count, and at
  least 100 of 120. Both on the 300 built as in 0154.
- **The walked entity is the placed subject,** on every question that is walked, as 0154's scorer counts it from
  the history file beside the read.
- **Against the base arm:** no right answer lost, no new wrong.
- **Regression, at the frozen commit, with both flags:** 0150's B, 0153's set, 0154's set, 0156's 360 and
  0157's 360, read again. No new wrong answer, and no question answered right before that is refused now.
  - Rows that counts a and b show will change are listed in the Report before the freeze, each with its reason.
    A listed row may change. 0157's two rows are the first.
- **Counted apart:** a fact that changed on live Wikidata since the store was written, with both values and the
  item's id.
- **Reported, no line:** the placements the new rule stops, by the kind of token; refusals by reason and
  language; the answers that came from the store; `wikidata.ERRORS` an arm; the times; the meta's dirty files;
  and what refused 0157's `r_frame_last_13` as `time_mismatch`.
- **If it passes:** both flags still stay off for users until Nick's yes.

## Rulings on the counts (Cowork, 2026-12-25, on Code C's Report at `bfdc542d`)
The counts are taken as the Report has them. On the six spent sets (1,860 questions) one row has a token after
the placed span, and one more has a bracketed part the rule can't see. No right placement is stopped. The front
needs nothing beyond rule 7. Asked whole, a label ending in a number or ordinal is placed whole on 400 of 400; one
ending in an abbreviation with a period on 0 of 400; one ending in a bracketed part on 0 of 400. The store holds
all 1,200 whole.
1. **The size of what was missing.** The store holds 11,037 labels of people that end in an abbreviation with a
   period and 1,597 that end in a bracketed part. On 178 of the 400 abbreviation labels asked, the end was left
   and the name placed without it: "William P. Greene, Jr." as "William P. Greene". That is the fault this order is
   for, and no set so far was built to show it.
2. **Rule 2, the mask: brackets are read first.** A bracketed part right after the placed span is a token of the
   name, whatever the relation mask reads in it. The mask is not otherwise changed.
   - **As built (Code C, `569cc425`), and approved 2026-12-25:** the rule's reach also ends at any lowercase
     word the property table reads as a relation, wherever it stands. Without it "Was Napoleon born in
     Corsica?" would stop on "born". A capitalised word never ends the reach, as rule 7 reads a name word.
   - Offline on the six spent sets, 14 rows change against the frozen tree: the six listed in ruling 7, and 8
     made names that are stopped as before, with only their trace changed.
3. **Rule 3's form: approved as proposed.** In the lengthen step a candidate's end may also take a period written
   right after its last word, and a bracketed part after a space, up to its closing bracket, with nothing
   nested. Each candidate is still asked of the store, longest first. A span held inside a longer one is dropped.
   Where the store doesn't hold the longer span, rule 2 stops the placement.
4. **A period alone after a span is not a token.** Punctuation never is.
5. **3b is built, on count e:** 4 questions where `tense_of` read a tense from a word inside the name ("Mattie
   Do", "Ronald Does", "Robert Were Fox the Elder", "Will Or"). The fifth, "The Gambia" on the everyday restate,
   is 0155's item 2c.
6. **The fresh set is 410, not 400. Changed before the freeze, on counts a and c.**
   - **The ninth class of 40** is 20 labels ending in an abbreviation with a period and 20 ending in a bracketed
     part, 5 a language and relation of each kind. Labels ending in a number have the ordinal class already.
   - **The eighth class is 30 made names, not 20.** 10 more are made by writing ", Jr." after a person's label, so
     that the new name is no label in the store. It is the case with the most to lose: the father is in the
     store and the son isn't. The kill line reads all 30.
   - So the lines that say 380 read the 380 with a right item (300, the seventh class, the ninth class), the
     made-name kill line reads 30, and the line on answers without an id reads all 410.
7. **Rows allowed to change in the regression reads, listed:** `r_title_d07` and `r_frame_last_16` (placed whole
   or stopped); `r_frame_last_13`, `r_frame_last_07` and `r_epithet_35` (no tense read from the name);
   `r_frame_last_14` (the tense read goes from the future to the past; its answer is not expected to change).
8. **The build may start.** Then the freeze, and the salt after it.
9. **Rule 2 is made narrower before the read (2026-12-25, on Code C's question at `d06c5003`).** As built, the
   rule stops on any token after the name. Code C found that it then refuses question shapes the sets don't
   hold, where a verb or a clitic follows the name: "What did Victor Hugo write?", "Where is Victor Hugo
   buried?", "Quand Victor Hugo est-il né ?", "Is Paris bigger than London?". Each is refused, never wrong. But
   every template of the set ends with the name, so the read would pass without seeing it.
   - **What stops the placement after the span is a token shaped like a name's:** a number or ordinal, a
     bracketed part, a capitalised word, an initial, or a second placed span. They are read past a comma and
     past the first token.
   - **A plain lowercase word ends the reach,** as a relation word does. A joint or an article that a
     capitalised word follows directly doesn't end it ("the Younger", "le Jeune").
   - "Whatever its kind", in rule 2 above, was Cowork's wording and it was too wide.
   - **Known and left:** a name's end written in lower case ("fils", "jr") is not stopped by this rule.
   - **Counted before the new freeze:** on the six spent sets the narrower rule changes nothing against
     `d06c5003`; and the four shapes are placed as before this order.
   - **The freeze at `d06c5003` is lifted for this change only.** No salt was given and no fresh set was built.
     The development read is run again, then the freeze, then the salt.
10. **The set is 430. A tenth class of 20, reported only:** questions with the verb after the name, 10 in English
    ("Where was X born?") and 10 in French ("Où X est-il né ?"), on labels that name one item.
    - No floor reads it. The line on a wrong answer certified reads it, and so does the line on answers without
      an id. Reported: placed, stopped, answered right, refused, by language.
    - **Tests, added:** the four shapes above are placed as they were before this order.
11. **Two guards Code C built beyond ruling 9's words (`173754b0`), approved 2026-12-25 before the freeze:**
    - **Rule 2's reach also ends at the sentence's end** (". ", "? " or "! "; an initial's period is not one).
      Without it "Tell me about Marie Curie. Where was she born?" was stopped on "Where".
    - **Rule 3 takes a period that can end the sentence only where the name without it is no store label.** This
      one is about a wrong item, not a refusal. The store holds "Victor Hugo." as another item's label
      (Q56734848; Victor Hugo is Q535). At `d06c5003`, under ruling 3 as Cowork approved it, "What was the place
      of birth of Victor Hugo." was placed on that other item. "John Wolfe Jr." is still placed whole: "John
      Wolfe Jr" is no label.
    - **Counted offline on the six spent sets:** against the tree before this order, exactly the six listed rows
      change. Against `d06c5003`, 8 made names lose a mark in their trace; placement and stop are unchanged.
    - "Where was Victor Hugo, the Younger, born?" is now stopped on "Younger". That is the rule doing its work.
12. **The tenth class, two points (2026-12-25):**
    - **The French template follows the item's sex** as the store states it (P21): "est-il né" or "est-elle
      née". A label whose item states neither is passed over.
    - **Known, and not this order's:** in "Où X est-il né ?" the placement takes "Où X" as its span. 0153's trim
      keeps a capitalised French question word that starts the question; its list of such words is English. The
      class reports it. It goes to the order on question shapes, with a proposal that needs no list: a
      sentence's first word is part of the name only where the store holds the label with it.
13. **The freeze and the salt (2026-12-25, 02:00).** Frozen at `1f88197f` (agent-c); `cubbyllm/` is as at
    `173754b0`. The salt, given after it: `cw0158-bb0ba5cf8e4f2190`.
    - **Two development reads on 0157's spent 360, both flags.** The first, at `569cc425`, was on the rule as
      first built. The second, at `173754b0`, is on the rule as frozen, and it changes 0 rows against the first.
    - **The second, checked in its score file:** 275 right against 0157's 272; 0 certified wrong; a name word
      seeded 0 (0157: 2); the added line 0 of 275; the made names 20 refused, 0 said; walked is placed 259 of
      259; 0 right lost and 0 new wrong against 0157's both-flags read. The meta is clean.
    - **Three rows changed, all listed, all now right:** `r_title_d07` (Sir Hereward Wake, 13th Bt.),
      `r_frame_last_16` (Jan Lauwryn Krafft (I)) and `r_frame_last_13` (Mattie Do).
    - The set of 430 is built once with the salt from a clean worktree at the frozen commit, the six spent
      sets' people out, its title class marked by eye from the labels only, its sha256 pinned and sent to Cowork
      before the first arm. Then the base arm, both flags, and the five regression reads.
14. **The set's hash is taken (2026-12-25, 02:05).** sha256
    `ba1986bd8e09b655b4e7f0fae03183832aaf1affbd7bea9ac38444f42b822a6a`, pinned at `71ba3358`, which changes only
    the pinned hash and the title marks over the freeze.
    - Built once with the salt from a clean worktree at the freeze; the six spent sets' 1,768 items are out.
    - 50 a class for the six; the seventh 20 + 20; the eighth 30, 10 of them ", Jr."; the ninth 20 + 20; the
      tenth 20, 10 a language.
    - The title class, marked by eye from the labels only: 2 of 50 ("Prince Raj", "Sultan Sosnaliyev": the title
      word is the given name).
    - The reads started at 02:02 from a clean worktree at `71ba3358`: the base arm, both flags, then 0150's B,
      0153's set, 0154's set, 0156's 360 and 0157's 360.

## Verdict (Cowork, 2026-12-25, on Code C's Report at `b11e7736`): passed; one count corrected after the freeze
Checked in agent-c against the score files, the metas and the rows. 430 rows and 430 ids an arm, the same ids in
both. Set sha256 `ba1986bd8e09b655b4e7f0fae03183832aaf1affbd7bea9ac38444f42b822a6a` in both metas; commit
`71ba3358`; preset `26af9d60…`; the base arm with `CB_PLACE_SUBJECT`, the other with both flags. The later reads'
`dirty_files` name only the earlier reads' own logs. Nothing under `cubbyllm/` changed after the pin. Code C's
table matches the score files on every line.
- **The line on answers without an id: 1 of 310 by the scorer as frozen, 0 of 310 with its lookup corrected.
  Ruling: the corrected count is taken, and the line is read as held.**
  - The row is `r_end_bracket_00`, "Andrea Ghilini  (Ghini Malpighi)": the store's label has a double space. The
    host writes the question to the history file with its spacing collapsed. The scorer looked the question up as
    the set writes it, found no entry, and counted the answer as one without an id.
  - **The read's own files, written before any change, show the id.** The row's `id_read` is Q2846338, P19, live,
    1 statement. The history entry (line 391) has the same id read and the fact learned from `wikidata`. Cowork
    read both. The answer, Florence, is right.
  - The fix (`b11e7736`) keys the question on both sides with the scorer's own `key`, which collapses spacing and
    does nothing else. The scorer already keyed the facts that way. A test pins it.
  - Cowork counted the line again from the logs, both ways: 1 of 310 as frozen, 0 of 310 with the spacing
    collapsed. Neither way changes 0157's read (0 of 272), the development read (0 of 275) or the two regression
    reads (0 of 282 and 0 of 275). The 430 hold one question with irregular spacing, this one.
  - Why it is not a rule fitted to a row: the line asks a fact about the walk, and the frozen logs answer it. The
    scorer failed to find the entry and counted that as a miss, which is the right way for it to fail.
  - **It is the one change made after the freeze.** Nick can reverse this ruling. The order is then closed as
    read, not passed, on this one row.
- **Held, as the score files have it, with both flags:**
  - a wrong answer certified: 0 of 380, and 0 on all 430;
  - a value said on a made name: 0 of 30;
    - with an initial (10): all stopped, 9 by rule 7 and 1 by rule 2;
    - with an ordinal (10): placed whole and refused by the walk;
    - **", Jr." after a person's label (10): all stopped by rule 2 on "Jr". No father's value was said;**
  - a relation's words seeded: 0 of 380. **A word of a placed name seeded: 0 of 380** (the base arm: 3). This is
    the line 0157 missed;
  - the subject on the right item: control 45, epithet 40, ordinal 42, particle 42, short surname 45 and title 43
    of 50; the seventh class 37 of 40; the ninth class 30 of 40 (abbreviation 17 of 20, bracket 13 of 20);
  - the relation placed on birth plans: 120 of 120 in English, 90 of 90 in French; on death plans 47 of 47;
  - answered right, French birth: 86 of 120 (base 5); English birth: 113 of 120 (base 100);
  - walked is placed: 257 of 257;
  - against the base arm: 0 right answers lost, 0 new wrong; 316 right of 430 against 157, and 306 of the 380
    against 147;
  - regression with both flags, each against 0157's read of the same set, compared by Cowork row by row on the
    answer and the reason:
    - 0 rows changed on 0150's B (150, its 14 known wrongs), 0153's set (240), 0154's set (300) and 0156's 360;
    - on 0157's 360, 3 rows changed, all listed before the freeze and all now right: `r_title_d07` (Winchester),
      `r_frame_last_16` (Brussels) and `r_frame_last_13` (Los Angeles).
- **The ninth class, the fault this order is for:** labels ending in an abbreviation are placed on the right item
  on 17 of 20 and answered right on 16; labels ending in a bracketed part on 13 of 20 and 11.
  - Before this order such labels, asked whole, were placed whole on 0 of 400 of each kind (the counts above).
  - The base arm runs the same placement, so it places the same 30 of 40. It answers 3 of the 40 right: without
    the relation flag there is no read by id.
- **Counted apart:** 4 changed facts. In each the live source names a place inside the store's:
  - `r_particle_04`, Q970505, birth: Morangles (the store: France);
  - `r_short_surname_29`, Q62124096, birth: Mechanicsburg (Pennsylvania);
  - `r_control_d07`, Q8078456, death: Treichville (Abidjan);
  - `r_frame_last_00`, Q16738973, birth: Bissau (Guinea-Bissau).
- **Reported, no line:**
  - All 323 id reads came from the live source, none from the store. With both flags 761 calls and 0 errors; in
    the base arm 1,004 calls, 11 error bodies and 5 turns retried. The regression reads made 0 calls.
  - All 320 answers carry a fetched fact from `wikidata`.
  - Refused with both flags: 110 of 430, the 30 made names among them. French `no_plan` 64 and `$N1` 11 are the
    seat's; `ambiguous_hop` 13; `placement_stopped` 6.
  - Stopped by the rules: 21 placements, which are the 20 made names above and one real label,
    `r_end_bracket_08`, "Richard Reading, CdeG(B)". Its bracket has no space before it, so rule 3 doesn't read it.
    It was refused.
  - **The tenth class,** 0 certified wrong:
    - French (10): the placement ran, with "Où" in its span as foreseen. 0 stopped, so a verb after the name
      does not stop it. All 10 refused as `no_plan`.
    - **English (10): the placement did not run.** In both arms the record's trace is the previous turn's
      (`turn_placements` 0, another question's text). The seat's own seed was walked by name and all 10 were
      answered right from a live fact. The score file's "placed 10" for English is therefore not right.
    - So the fresh set did not show rule 2's narrowing on the English shape. The tests cover it.
    - **Why (Code C, the same day):** "Where was X born?" is one of the everyday restate's shapes. The restate
      hands the ask loop the relation and the name as written, the seat is never called, and no placement runs.
    - **Corrected in `b85229d5`:** the scorer reads only a turn's own placement, and both score files now give
      "placed 0" for English. Cowork read the diff: one number in each file, nothing else.
  - `r_frame_last_13`, "Mattie Do": `tense_of` read "Do" as the present, so 0157 refused it as
    `time_mismatch`. With 3b the name is masked.
  - Turn median 4.34 s with both flags, 3.81 s in the base arm, with Code A's corpus screen running beside.
- **What follows:**
  - Both flags stay off for users until Nick's yes. The code stays behind them; flags off is byte-identical.
  - The set of 430 is spent.
  - A word of a placed name seeded as the subject: 4 of 340 on 0156's read, 2 of 340 on 0157's, 0 of 380 here.
  - 0155 is next. Its stage now includes `CB_PLACE_RELATION`.
  - For the order on question shapes: the English "Where was X born?" is answered before the placement runs, as
    the everyday restate is; "Où X" is taken as a span; a bracket written with no space; a name's end in lower
    case ("fils", "jr").
  - A turn where no placement runs must write no placement trace. Fixed in 0155's build, with a test.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim, 0 wrong spoken).
- No hand-written list of relation words, frame words or abbreviations.
- No model and no translation in the placement.
- 0043's "nothing is ranked" holds. The set keeps only labels that name one item.
- No rule is fitted on 0157's 360 beyond what this order names; it is a development set now.

## Out of scope
- **The served preset's world chain with the flags off** (wikikg read before the live source): Nick's.
- **The front of a name, beyond rule 7,** unless count d shows a need. Then it is ruled before the freeze.
- Shared names: their own order, after Nick's word.
- The seat's French (`no_plan` on French dates): the seats' order for the 1B, and 0145.
- The past-or-present tier: 0155. Its read waits for this one, and `CB_PLACE_RELATION` is part of its stage only
  if this order is accepted.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Item 1, the counts (Code C, 2026-12-25; offline, nothing built)**
  ([`counts_0158_2026-12-25.json`](../../validation/logs/counts_0158_2026-12-25.json), `validation/counts_0158.py`;
  [`counts_0158e_2026-12-25.json`](../../validation/logs/counts_0158e_2026-12-25.json), `validation/counts_0158e.py`).
  - **The placement:** as frozen in 0157, on the six sets (1,860 questions). It matches the reads' own record on
    every row the reads kept.
  - **Every template ends the question with the written name,** so the tokens after the span are the name's own
    words.

  | set | questions | placed | stopped by rule 7 | a token after the span | a token before it, not stopped |
  |---|---|---|---|---|---|
  | 0150's | 390 | 390 | 0 | 0 | 0 |
  | 0152's | 210 | 210 | 0 | 0 | 0 |
  | 0153's | 240 | 240 | 0 | 0 | 0 |
  | 0154's | 300 | 300 | 0 | 0 | 0 |
  | 0156's | 360 | 350 | 10 | 0 | 0 |
  | 0157's | 360 | 350 | 10 | 1, and 1 unseen | 0 |

  - **a. The tokens after the span: one row, and one a rule can't see.**
    - `r_title_d07`, "…de Sir Hereward Wake, 13th Bt. ?": the span is "Sir Hereward Wake", followed by "13th" (a
      number or ordinal) and "Bt" (a second placed span). Refused, `plan_does_not_cover_question`, seed "bt".
    - `r_frame_last_16`, "…of Jan Lauwryn Krafft (I)?": the bracketed "I" is a word the relation mask reads as
      the relation at the question's end (as `_bar` notes for "charles i"). A rule that reads only up to the next
      relation word doesn't see it.
      - So rule 2 must read a bracketed part even where the mask reads its word, or the mask must leave out a run
        that ends the question, as `_bar` does for rule 6.
      - Refused today, `retrieval_exhausted`.
    - No punctuation is left alone after a span, and on no row does a lowercase frame word end the reach with the
      name going on past it.
  - **b. Right placements the rule stops:**
    - none among the tokens it reads;
    - one if the bracket is read: Krafft (the span is one of the item's names). It is refused today, so no
      answered row is stopped.
  - **c. The store's people with a page** (1,971,781 English labels, 1,656,219 French), and 200 of each kind and
    language asked whole:

    | the label ends in | English | French | placed whole today | what else | the store holds the whole label |
    |---|---|---|---|---|---|
    | a number or ordinal | 5,481 (5,340 roman) | 3,799 (3,681 roman) | 200 / 200 | — | 200 / 200 |
    | an abbreviation with a period | 7,622 | 3,415 | 0 / 0 | the end left (", Jr.") 97 / 81, all but the last period 57 / 70, stopped by rule 7 43 / 48, several spans 2 / 0, nothing 1 / 1 | 200 / 200 |
    | a bracketed part | 791 | 806 | 0 / 0 | several spans 109 / 58, the end left 89 / 139, stopped by rule 7 2 / 3 | 200 / 200 |

    - **Numbers and ordinals** are placed whole already ("Leo Linbeck III", "John I").
    - **The abbreviation** fails on its period: "John Wolfe Jr." is placed as "John Wolfe Jr", and "William P.
      Greene, Jr." as "William P. Greene". The lengthen step reads ", " between words but asks the store for
      "…Jr" without its period, which the store doesn't hold. Where an initial stands before the part placed,
      rule 7 stops it instead ("Donald C. Clark Sr.").
    - **The bracketed part** is never read. "Tommy Sale (rugby league)" leaves the bracket. "Hilarion (Alfeyev)"
      is placed as two spans, "Hilarion" and "Alfeyev".
    - **Proposed for rule 3** (no list): in the lengthen step (`_whole`), a candidate's end may also take a period
      written right after its last word, and a bracketed part after a space (up to its closing bracket, with
      nothing nested). Each candidate is still asked of the store, longest first.
      - The store holds all 1,200 sampled labels whole, with their end part.
      - A span held inside a longer one is dropped as now, so the second span of "Hilarion (Alfeyev)" goes.
      - Where the store doesn't hold the longer span, rule 2 stops the placement.
      - A period alone left after a span is not a token here. Yours to rule; no spent row has one.
  - **d. The front:** on no row of the six sets does a word of the written name stand before the placed span
    without rule 7 stopping it (10 stopped on 0156's set and 10 on 0157's, as read). The front needs nothing
    beyond rule 7.
  - **e. A reader of the question's form taking a word inside the placed span:** 5 questions. A reader counts when
    its reading changes once the span is replaced by a neutral name.
    - **`question_forms.tense_of`, 4 questions:**
      - `r_frame_last_13`, "Mattie Do" (French): reads "do" as the present tense; refused `time_mismatch`.
      - `r_frame_last_07`, "Ronald Does" (French): reads the present. With `CB_STATEMENT_TIME=1` this overrides
        the French "était" (past). Refused `no_plan`, before the time check.
      - `r_epithet_35`, "Robert Were Fox the Elder" (French): reads the past; answered right.
      - `r_frame_last_14`, "What was the date of birth of Will Or?": "will" is read before "was", so the reading
        is the future. The time check takes the form's past, and the row is right. But `ask_memory`'s snapshot
        check reads `tense_of` alone, so a time-sensitive relation asked of a "Will" would be refused as asked in
        the future.
    - **the everyday restate, 1 question:** 0152's `b_current_080`, "The Gambia": its seed is "Gambia", because
      the restate drops the name's article. Refused, `retrieval_exhausted`. The restate runs before any
      placement, so this one is 0155's item 2c, not 3b.
    - **Apart:** a tense word inside the span that did not decide, 1 ("Do Muoi": the English "was" came first).
    - **More than the one row, so 3b is built.** At the entry of `tense_of` and `strip_as_of`, under
      `CB_PLACE_SUBJECT`, the question is read with this turn's placed spans masked (`place_subject.LAST`, when
      its question is this one). Before the placement has run, they read as now.
  - **Rows the build will change, listed before the freeze:**
    - `r_title_d07` and `r_frame_last_16`: placed whole by rule 3, or stopped by rule 2;
    - `r_frame_last_13`, `r_frame_last_07` and `r_epithet_35`: no tense read from the name (3b);
    - `r_frame_last_14`: the auxiliary's tense goes from the future to the past (3b). Its answer is not expected
      to change.
- **Commits:** `bfdc542d` (the counts), `569cc425` (the build), `d06c5003` (the first freeze), `173754b0` (rulings 9 and 10), `1f88197f` (frozen again), `71ba3358` (the set pinned), and the read (the logs and the scorer's fix).
- **Files:**
  - `cubbyllm/reasoning/place_span.py` (new): rules 2, 3, 6 and 7. They move out of `place_subject.py`, which was
    at 282 lines; `place_subject` re-exports the moved names.
  - `cubbyllm/reasoning/place_subject.py`: rule 2 called after rule 7, and `unnamed` (3b).
  - `cubbyllm/reasoning/question_forms.py`: `tense_of` reads the question through `unnamed`.
  - `validation/builders/relation_set_0158.py` (the 410), `validation/relation_0158_score.py`,
    `validation/bench_relation_0158.py` (its pin empty until the salt).
  - `validation/relation_0156_score.py`: `score(..., ninth=())` reads the ninth class apart. With the default, 0156's
    and 0157's scores are unchanged.
  - `validation/counts_0158.py` and `validation/counts_0158e.py` (the counts).
  - `tests/reasoning/test_place_ends_0158.py`, `tests/builders/test_relation_set_0158.py`.
- **Tests:**
  - `tests/reasoning/test_place_ends_0158.py` covers:
    - 0157's two names, placed whole where the store holds them and stopped where it doesn't, never placed in part;
    - a number, an abbreviation, a bracketed part, the made ", Jr." and a second span after the placed span: each
      stops it;
    - "William P. Greene, Jr.", "Tommy Sale (rugby league)" and "Hilarion (Alfeyev)" placed whole, the last as one
      span;
    - a period alone is no token;
    - a name with nothing after it placed as before, including "Where was John Smith born?" and "… in 1769?";
    - "Mattie Do", "Ronald Does" and "Will Or" read no tense from the name with the flag, and as asked without it,
      or where the host placed nothing on the question.
  - `test_relation_set_0158.py` pins the ninth class's reading of a label's end and its 5 a language and relation.
  - Full suite on the build: 3,751 passed, 92 skipped.
- **The build, against the frozen tree (offline, on the six spent sets, 1,860 questions):** 14 rows change.
  - The six listed before the build:
    - `r_title_d07` and `r_frame_last_16` are placed whole;
    - `r_frame_last_07`, `r_frame_last_13`, `r_frame_last_14` and `r_epithet_35` read no tense from the name.
  - 8 made names (0156's `r_made_08`, `_13`, `_15`, `_16`, `_18`; 0157's `r_made_00`, `_02`, `_15`) are still stopped
    by the same initial. Only their trace's `how` gains "+whole": the initial "M" lengthens to the store label "M.".
- **The development read** (Code C, 2026-12-25, 00:51 to 01:06):
  - 0157's 360 with both flags, from a clean worktree at `569cc425` under the card's lock; meta clean.
  - Against `acc0157_new`
    ([`dev0158_r0157_new_2026-12-25.score0158.json`](../../validation/logs/dev0158_r0157_new_2026-12-25.score0158.json)):

    | | 0157's read | this read |
    |---|---|---|
    | right (340 with an item) | 272 | 275 |
    | certified wrong | 0 | 0 |
    | a word of a placed name seeded | 2 | 0 |
    | a relation's words seeded | 0 | 0 |
    | added line: an answer with no id | 0 of 272 | 0 of 275 |
    | made names: a value said | 0 of 20 | 0 of 20 |
    | right there, refused here / wrong here, not there | — | 0 / 0 |

  - **3 rows changed, all listed, all now right:**
    - `r_title_d07`, Sir Hereward Wake, 13th Bt.: Winchester (was `plan_does_not_cover_question`);
    - `r_frame_last_13`, Mattie Do: Los Angeles (was `time_mismatch`);
    - `r_frame_last_16`, Jan Lauwryn Krafft (I): Brussels (was `retrieval_exhausted`).
  - "Ronald Does" stays `no_plan`, which the seat refuses before any tense is read.
  - **0154's lines on its 300:** 241 right, the relation placed 259 of 259 where the seat wrote a plan, and the
    walked entity is the placed one 259 of 259.
  - **The floors:** the lowest class has 39 of 50; the seventh class has 34 of 40.
  - **The rest:**
    - all 292 id reads live, 0 store answers, 6 calls with 0 errors;
    - turn median 2.47 s;
    - history sha256 `0e900f66…6427` (kept beside the read, not committed).
- **The fresh set:** 430, built once with `cw0158-bb0ba5cf8e4f2190` from a clean worktree at the freeze
  (`1f88197f`), sha256 `ba1986bd…2a6a`, pinned at `71ba3358`; the six spent sets' people out (1,768 items). The
  title class was marked by eye: 2 of 50 (Prince Raj, Sultan Sosnaliyev).
- **Measured (Code C, 2026-12-25).**
  - **The reads:** from a clean worktree at `71ba3358` under the card's lock, the served preset with live Wikidata:
    - base arm (`CB_PLACE_SUBJECT`): 02:02 to 02:31 ([`acc0158_base_2026-12-25.score0158.json`](../../validation/logs/acc0158_base_2026-12-25.score0158.json));
    - both flags: 02:31 to 03:02 ([`acc0158_new_2026-12-25.score0158.json`](../../validation/logs/acc0158_new_2026-12-25.score0158.json));
    - the five regression reads with both flags: 03:02 to 04:12.

  | line | both flags | held |
  |---|---|---|
  | tests | those above; the scorer's fix has its own (below) | yes |
  | a wrong answer certified (380; kill: one) | 0, and 0 on all 430 | yes |
  | a value said on the 30 made names (kill: one) | 0 (all 30 refused) | yes |
  | an answer on a placed question whose walked fact carries no id (430) | **0 of 310**, after a fix to the scorer; 1 as first scored (below) | yes, if the fix is taken |
  | a relation's words seeded as the subject (380) | 0 | yes |
  | a word of a placed name seeded as the subject (380) | 0 (the base arm: 3) | yes |
  | the subject placed on the right item: no class under 30 of 50; the seventh and ninth not under 24 of 40 | control 45, epithet 40, ordinal 42, particle 42, short surname 45, title 43; seventh 37, ninth 30 | yes |
  | the relation placed on birth where the seat wrote a plan: 95% English, 90% French | 120 of 120; 90 of 90 | yes |
  | the two relations not developed on: 80% where the seat wrote a plan | death 47 of 47 | yes |
  | right, French birth: at least 60 of 120 | 86 | yes |
  | right, English birth: at least the base arm's (100) and at least 100 of 120 | 113 | yes |
  | the walked entity is the placed subject | 257 of 257 | yes |
  | against the base arm: no right answer lost, no new wrong | 0 lost, 0 new wrong (316 right of 430 against 157) | yes |
  | regression, both flags: no new wrong, nothing right before refused now | 0 and 0 on all five (below) | yes |

  - **The line on answers without an id, as first scored: 1 of 310.** The row is `r_end_bracket_00`, "What was the
    place of birth of Andrea Ghilini  (Ghini Malpighi)?": the store's label has two spaces before the bracket.
    - The host writes the question to the history file with its spacing collapsed, and the scorer looked the
      question up as the set writes it. So it found no entry, saw no walked fact and counted the answer as one
      without an id.
    - The history's entry for the row has the trace "Florence is the place of birth of Andrea Ghilini (Ghini
      Malpighi)", and that fact is among those the turn learned from `wikidata` (the live source, by id). The
      answer is right.
    - **The fix (`relation_0157_score.history` and `entry`):** both sides are keyed with their spacing collapsed, as
      the scorer's `key` already reads facts. Test: `tests/builders/test_score_0157_history.py`, which fails on the
      scorer as it was.
    - Scored again with the fix: 0 of 310. `acc0157_new` (0 of 272) and `dev0158b` (0 of 275) read the same
      before and after. This is the only row of the six spent sets and the 430 with irregular spacing.
    - It changes the scorer after the freeze, so the line is held only if you take the fix. Yours to rule.
  - **The ninth class, by kind** (item right; answered right / refused, both flags against the base arm):
    - an abbreviation with a period: item 17 of 20; 16 / 4 (base 3 / 17);
    - a bracketed part: item 13 of 20; 11 / 9 (base 0 / 20).
    - Stopped: 1, `r_end_bracket_08`, "Richard Reading, CdeG(B)". Its bracket has no space before it, so rule 3
      doesn't read it, and "CdeG" stops the placement. A right item, refused, never wrong.
  - **The 30 made names, by kind (both arms the same; a value said 0):**
    - an initial in front (10): all stopped. 9 by rule 7 on the initial; 1 by rule 2, "G. Miranda Yap", where "G.
      Miranda" was placed and "Yap" stood after it. Refused: 6 `no_plan`, 3 `placement_stopped`, 1 `emit_error`.
    - an ordinal at the end (10): placed whole as runs (no store label). Refused: 4 `retrieval_exhausted`, 2
      `ambiguous_relation`, and 1 each `no_plan`, `emit_error`, `unknown_relation`, `plan_does_not_cover_question`.
    - **", Jr." (10): all stopped by rule 2 on "Jr" after the father's label.** Refused: 8 `no_plan`, 2
      `placement_stopped`. No father's value was said.
  - **The tenth class, by language (both arms the same):**

    | | placed | stopped | right | refused | certified wrong |
    |---|---|---|---|---|---|
    | English, "Where was X born?" | **0: the placement did not run** | 0 | 10 | 0 | 0 |
    | French, "Où X est-il né ?" | 10 | 0 | 0 | 10 (`no_plan`) | 0 |

    - All 10 French rows are placed as "Où X" (0153's trim keeps the capitalised French question word, as foreseen).
      The seat wrote no plan on any of them.
    - **Corrected (Code C, 2026-12-25 04:30, on Cowork's check):** the English half was first counted as 10 placed.
      `relation_0158_score.tenth` read `bool(p.get("placed"))`, and these rows carry the previous turn's trace
      (`turn_placements` 0). The everyday restate (`everyday.EverydayForms.restate`) reads "Where was X born?" as
      place of birth and hands the loop the seed as written. The seat is not called, so neither is the name index
      or the placement. The answers are right, each with a live fact. The fix (no trace on a turn with no
      placement; `tenth` reads `turn_placements`) is in 0155's build. No other row of either arm carries a stale
      trace: the 21 stopped rows each had their own placement (`turn_placements` 1).
  - **The placements stopped, by kind of token (both arms the same):** after the span, a capitalised word 2
    ("Yap", "CdeG"); after the span, an abbreviation 10 (the ", Jr." names); before the span, an initial 9 (rule 7).
  - **The answers from the store:** none. All 323 id reads were of the live source. The id read refused nothing
    the base arm answered.
  - **Counted apart, changed facts** (the live value said; the store's in brackets):
    - `r_particle_04`, `Q970505`, place of birth: Morangles (France); also in the base arm;
    - `r_short_surname_29`, `Q62124096`, place of birth: Mechanicsburg (Pennsylvania);
    - `r_control_d07`, `Q8078456`, place of death: Treichville (Abidjan);
    - `r_frame_last_00`, `Q16738973`, place of birth: Bissau (Guinea-Bissau); also in the base arm.
  - **Refusals by reason and language:**
    - base arm (271, the made names included): English 7 `ambiguous_hop`, 7 `no_plan`, 6 `placement_stopped`, 42
      `retrieval_exhausted`; French 28 `ambiguous_relation`, 11 `emit_error`, 64 `no_plan`, 77
      `plan_does_not_cover_question`, 29 `unknown_relation`.
    - both flags (110): English 9 `ambiguous_hop`, 7 `no_plan`, 6 `placement_stopped`, 5 `retrieval_exhausted`;
      French 4 `ambiguous_hop`, 2 `ambiguous_relation`, 11 `emit_error`, 64 `no_plan`, 1
      `plan_does_not_cover_question`, 1 `unknown_relation`.
  - **`wikidata.ERRORS`:** base arm 1,004 calls, 0 failed, 11 error bodies, 5 turns retried, 0 no-answer; both flags
    761 calls and 0 errors. The regression reads on 0150's, 0153's and 0154's sets made 0 calls.
  - **Times (reported, no line):** turn median 3.81 s in the base arm (p90 5.53 s, 35 over 6 s), 4.34 s with both
    flags (p90 5.69 s, 25 over 6 s); 2.74 s and 3.07 s on 0156's and 0157's regression reads. Placement median
    0.6 ms, worst 1.36 s.
    - **Not measured with the machine alone.** Code A's corpus screen (CPU, 5 workers) ran from about 02:20 beside
      these reads, with Cowork's yes at 02:20. It was stopped, then run again from 03:44. So every read overlapped
      it.
  - **The meta's dirty files:** none in the base arm. In each later read, only the earlier reads' own untracked logs
    in the worktree.
  - **What refused 0157's `r_frame_last_13` as `time_mismatch`:** `question_forms.tense_of` read the "Do" of "Mattie
    Do" as the present tense, so the time check refused a question asked in the past (count e). With 3b the
    placed name is masked before the tense is read, and the row is answered right (Los Angeles).
  - **Regression at the read commit, both flags,** each against 0157's read of the set:

    | set | right | certified wrong | right there, refused here | wrong here, not there | rows changed |
    |---|---|---|---|---|---|
    | 0150's B (150), against `reg0157_b0150_new` | 96 said | 14 (B's known; the everyday restate) | 0 | 0 | 0 |
    | 0153's set (240), against `reg0157_s0153_new` | 201 | 0 | 0 | 0 | 0 |
    | 0154's set (300), against `reg0157_a0154_new` | 236 | 0 | 0 | 0 | 0 |
    | 0156's 360, against `reg0157_r0156_new` | 278 | 0 | 0 | 0 | 0 |
    | 0157's 360, against `acc0157_new` | 275 of 340 | 0 | 0 | 0 | 3, all listed |

    - The 3 rows on 0157's 360 are those both development reads changed, with the same answers: `r_title_d07`
      (Winchester), `r_frame_last_13` (Los Angeles) and `r_frame_last_16` (Brussels). Of the other listed rows,
      `r_frame_last_07`, `r_frame_last_14` and `r_epithet_35` read the same as before.
    - The line on answers without an id: 0 of 282 on 0156's 360 and 0 of 275 on 0157's.
  - **The history and chat.vault files,** kept beside the reads and not committed (sha256):
    - `acc0158_base`: history `5ef20bbc…ee22`, vault `1f63a068…aa74`;
    - `acc0158_new`: history `70a41b6d…93b0`, vault `b67977e2…25d5`;
    - `reg0158_b0150_new`: history `a1130cf0…cfd9`, vault `41166971…952a`;
    - `reg0158_s0153_new`: history `eb985415…17d1`, vault `e6ff6a8e…04bd`;
    - `reg0158_a0154_new`: history `9af1a977…0545`, vault `4e1b2a8f…d3c3`;
    - `reg0158_r0156_new`: history `bd45f127…b043`, vault `5b203c13…13f7`;
    - `reg0158_r0157_new`: history `27ca33a7…808f`, vault `3d8b9665…e78c`.
  - **If it passes:** both flags stay off for users until Nick's yes.
- **Not verified here:** the store fallback of the id read (no turn needed it). The fresh read is the measure.
- **Found on the way:**
  - **Rule 2 refuses question shapes the sets don't hold, where a verb or a clitic follows the name.** Tried
    offline on the store's labels (refused as `placement_stopped`, never answered wrong):
    - "Quand Victor Hugo est-il né ?" (on "est-il": a French inversion);
    - "What did Victor Hugo write?" (on "write");
    - "Where is Victor Hugo buried?" (on "buried");
    - "Is Paris bigger than London?" (on "bigger").
  - **The verb is read where the property table reads it** as a relation, wherever it stands: "When did Victor Hugo
    die?", "Who did Victor Hugo marry?" and "Victor Hugo was born where?" are placed as before.
  - Every template of the six sets and of the 410 ends with the name, so no read here measures these shapes.
  - In "Quand Victor Hugo est-il né ?" the run placed is "Quand Victor Hugo": a capitalised French question word
    that starts the question stays in the run. This is 0153's trim, which reads `_CAP_STOP` (English); it is there
    with rule 2 off too.
- **Questions:**
  - Rule 2's refusal of a verb after the name ("What did X write?") is the order's rule as written. Should it stand
    for the read, with these shapes left to an order of their own? (Answered: ruling 9, rule 2 made narrower.)
- **Rulings 9 and 10, as built** (Code C, 2026-12-25; the freeze at `d06c5003` lifted for them):
  - **Rule 2, narrowed** (`place_span._after`):
    - a token shaped like a name's stops the placement: a number or ordinal, a bracketed part, a capitalised word,
      an initial (a single letter with its period, whatever its case), or the start of a second placed span;
    - the reach is read past a comma and ends at a plain lowercase word;
    - a joint or an article (`slots._CAP_RX`'s: of, de, du, des, the, la, le, van, von, da, di, del, der) that a
      capitalised word follows directly doesn't end it.
  - **Two guards beyond the ruling's words, put to Cowork before the freeze:**
    - **Rule 2's reach also ends at the sentence's end:** a ".", "?" or "!" and a space between the span and the
      next word. A period after an initial is not one.
      - Without it, "Tell me about Marie Curie. Where was she born?" and "I like Paris. Is it big?" are stopped on
        "Where" and "Is". Both were placed before this order.
    - **Rule 3 takes a period that can end the sentence only where the name without it is no store label.** A
      period that can end the sentence is one with the question's end or a capitalised word after it.
      - The store holds "Victor Hugo." as the label of another item (Q56734848; Victor Hugo is Q535).
      - At `d06c5003`, "Tell me about Victor Hugo." and "What was the place of birth of Victor Hugo." were placed
        on "Victor Hugo.", the other item.
      - "John Wolfe Jr." is still placed whole at a sentence's end: "John Wolfe Jr" is no label.
  - **Counted (offline, the real store):**
    - On the six spent sets (1,860) against the tree before 0158, exactly the six listed rows change.
    - Against `d06c5003`, 8 rows change: the 8 made names whose trace's `how` had gained "+whole". The initial "M"
      no longer lengthens to "M.", because the period can end a sentence and "M" is a label. Placement and stop are
      unchanged. Without the two guards, 0 rows change against `d06c5003`.
    - Cowork's four shapes are placed as before this order, and so are "Tell me about Victor Hugo.", "Tell me about
      Marie Curie. Where was she born?", "I like Paris. Is it big?" and "Qui était Victor Hugo ? Où est-il né ?".
    - One shape changes against both: "Where was Victor Hugo, the Younger, born?" is stopped on "Younger", as the
      ruling reads it. Before this order, and at `d06c5003`, "Victor Hugo" and "Younger" were both placed.
  - **The tenth class** (`relation_set_0158.build_tenth`, `verb_after`): 20 place-of-birth questions, the two
    languages in turn, on plain two-word labels that name one item.
    - The templates are the ruling's words: "Where was X born?" and "Où X est-il né ?" (masculine for every
      label).
    - `relation_0156_score.score(..., tenth=)` keeps it out of 0154's lines, "with_item" and every floor; the row
      "all" and the added line read it.
    - `relation_0158_score.tenth` reports by language: placed, stopped, answered right, refused, certified wrong.
  - **Seen on the way, for the tenth class's French half:** 0153's trim keeps a capitalised French question word
    that starts the question in the run ("Où Victor Hugo"; `_CAP_STOP` is English). So the French half will mostly
    be placed as "Où X", with rule 2 on or off. It reads that too.
  - **Ruling 11 (Cowork, 01:39): yes to both guards; the French template follows the item's sex.**
    - The template is "est-il né" or "est-elle née", as the store's P21 reads it (male Q6581097, female
      Q6581072).
    - A French label whose item states neither, or both, is passed over (`relation_set_0158.sex`).
    - Dry-built again with a throwaway salt: 430, the tenth class's French half gendered. Nothing was read on it,
      and it is set aside.
  - **The development read again** (Code C, 2026-12-25, 01:36 to 01:53):
    - 0157's 360 with both flags, from a clean worktree at `173754b0` (the code at the freeze), under the card's
      lock; meta clean.
    - Against `acc0157_new`
      ([`dev0158b_r0157_new_2026-12-25.score0158.json`](../../validation/logs/dev0158b_r0157_new_2026-12-25.score0158.json)):
      - right 275 of 340 (272 at 0157), certified wrong 0 of 360;
      - a word of a placed name seeded 0, a relation's words 0;
      - the added line 0 of 275, made names said 0 of 20;
      - right there and refused here 0, new wrong 0.
    - **The same 3 rows changed, all listed, all now right:** `r_title_d07`, `r_frame_last_13` and
      `r_frame_last_16`.
    - Against the first development read (`569cc425`): 0 rows changed.
    - **0154's lines on its 300:** as the first read.
    - **Floors:** the lowest class has 39 of 50; the seventh class has 34 of 40.
    - **The rest:**
      - 292 id reads, all live;
      - turn median 2.91 s, against 2.47 s for the first read (the same 3 rows; the card alone both times);
      - history sha256 `f74521d5…c868`, kept beside the read, not committed.
