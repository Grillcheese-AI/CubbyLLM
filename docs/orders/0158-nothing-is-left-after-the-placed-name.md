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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
