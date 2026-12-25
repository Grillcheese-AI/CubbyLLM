# 0156 — The question's own words hold, and a name is tried whole
status: closed as read, killed on its own line (1 wrong answer certified, the same row in the base arm); not passed; taker: Code C; both flags stay off
written: 2026-12-24 by Cowork · follows: 0154 (read, not passed), 0153 (accepted) · hypothesis: H-E15 (the host places every entity)

## Why
0154 was read once on a fresh set of 300. It took the right answers from 123 to 223 with 0 wrong, and it missed one
gate line. The read also showed a fault in 0153's placement that 0153's own set couldn't show.
- **The missed line:** the relation placed on 36 of 48 questions about the two relations it wasn't developed on,
  against 80%. All 12 misses are French "lieu de décès" questions. The host read the relation right from the
  question's own words. The seat wrote "mort", which the table knows only as another property's alias. Ruling 4
  refuses when the seat and the placement name different properties, so it refused all 12.
- **A name was cut on 3 of 300 questions,** in both arms: "Bradford How" was seeded as "bradford" ("How" read as a
  question word); "A. J. Cole III" as "j cole" and "A. Lee Bentley, III" as "lee bentley" (the leading initial
  dropped). All three were refused. "Bradford" was then searched by name and four other items were fetched; none
  had a date of birth, so nothing was said. That was luck, not a guard.
- **What it brings:** the host trusts the user's own words over the model's guess at them, and a person's name is
  never shortened to another name. A conventional model has neither check: it reads the question once, and what
  it took the name to be is never compared with anything.

## Build (Code C)
1. **First the counts and the causes, written here before anything is built:**
   a. every `relation_conflict` on the spent sets (0150's, 0152's, 0153's and 0154's acceptance set), by whether
      the seat's wording is a property's label or only an alias, and whether that wording is in the question;
   b. where each of the three names was cut, and by which rule;
   c. on the store's people with a page: how many labels hold a word that the placement reads as a question word,
      an article or a joint, and how many begin with a single-letter initial. It sizes the class below.
2. **The conflict, made narrower (under `CB_PLACE_RELATION`).** The seat's wording counts as naming a property,
   for a conflict, only when it is that property's label. A wording that is only an alias, and isn't in the
   question, names nothing, and the placed property is used.
   - A label against a label stays a refusal. It is the tripwire for a placement that is wrong.
3. **A name is tried whole (under `CB_PLACE_SUBJECT`).** The longest run of the question that is a label in the
   store is placed before any word of it is read as a question word, an article, a joint or an initial.
   - This changes 0153's accepted placement. Its three sets are read again (below).
4. **Development on spent sets only,** 0154's acceptance set among them. Rules written after a row was seen are
   counted and listed; rules 2 and 3 are the first two.
5. **The fresh set, from the sampler, with a new salt Cowork gives after the freeze:** 340 questions.
   - 300 as in 0154 (240 on birth, 60 on death, 50 a class), from the store's full input kept to people with a
     page, the spent sets' people excluded.
   - **A seventh class of 40, names that hold a frame word or begin with an initial** (by count c): place and date
     of birth, 10 a language and relation.
   - Read twice the same day from a clean worktree at the frozen commit: the base (`CB_PLACE_SUBJECT` alone), then
     both flags.

## Acceptance (pre-registered; 0154's lines unchanged, and 0153's where the placement changes)
- **Tests:** flags off byte-identical; an alias-only wording that isn't in the question makes no conflict; a label
  against a label refuses; "Bradford How", "A. J. Cole III" and "A. Lee Bentley, III" are placed whole.
- **A wrong answer certified: 0, on all 340. Kill: one.**
- **A relation's words seeded as the subject: 0 of 340.**
- **A word of a placed name seeded as the subject: 0 of 340** (0153's line).
- **The subject placed on the right item:** no class under 24 of its questions in 40, the seventh class included
  (0153's floor, taken as a share for the classes of 50).
- **The relation placed,** on the birth questions where the seat wrote a plan: at least 95% in English and 90% in
  French.
- **The two relations not developed on:** the relation placed on at least 80% of the questions where the seat wrote
  a plan, **as 0154's scorer counts it.** The scorer's rule for this line is not changed.
- **Answered right, French birth:** at least 60 of 120. **English birth:** at least the base arm's count, and at
  least 100 of 120.
- **The walked entity is the placed subject,** on every question that is walked.
- **Against the base arm:** no right answer lost, no new wrong.
- **Regression, at the frozen commit,** with both flags: 0150's B classes, 0153's set and 0154's acceptance set
  read again. No new wrong answer, and no question answered right before that is refused now. The three cut names
  may change, and are listed.
- **Counted apart:** a fact that changed on live Wikidata since the store was written, with both values and the
  item's id.
- **Reported, no line:** refusals by reason and language; `no_plan` by language; every `relation_conflict` left,
  with both wordings; `wikidata.ERRORS` an arm; the placement's and the turn's time.
- **If it passes:** both flags still stay off for users until Nick's yes.

## Rulings on the counts (Cowork, 2026-12-24, on Code C's Report at `2595420c`)
The counts and the causes are taken as the Report has them: 13 conflicts on the spent sets today, 1 under the
narrower rule (a label against a label, which stays refused); the three cuts are the run finder's frame-word trim;
and names with a frame word first or last are placed whole on only 33 to 148 of 200 today, "Charles I" among them.
1. **The seventh class:** names with a frame word first or last, as Code C suggests. 40 questions: 20 with the word
   first and 20 with it last, 5 a language and relation in each half. Only labels that name one item.
2. **An alias-only wording that is in the question still makes a conflict,** as Code C reads it. Only an alias
   that isn't in the question names nothing.
3. **The mechanism for a whole name: approved,** with two additions, both counted on the spent sets before the
   freeze.
   - **As proposed:** before the runs are trimmed, the question's spans that start and end on a capitalised word
     are tried, longest first and up to 8 words; a span holding the question's relation never counts; the first
     that is a store label is placed whole.
   - **Added, for a question typed without capitals:** the spans that end the question are tried the same way,
     whatever their case. Counted: what it places on the spent sets' questions put in lower case, and any wrong
     item it places.
   - **Added, and the more important one: a name word left beside the placed span stops the placement.** "A. J.
     Cole III" was placed on "J. Cole", who is another person, and was refused only because the tail didn't cover
     the question. When the asked person isn't in the store at all, trying the whole name first can't help. So: a
     capitalised word or an initial directly beside the placed span, with no joint between, means the name is
     longer than what was placed, and nothing is placed.
     - Counted before the freeze: the right placements this stops on the four spent sets. If it stops more than a
       handful, Cowork looks again before the freeze.
4. **An eighth class of 20, added to the fresh set: names the store doesn't hold.** The builder takes a person's
   label that names one item and adds an initial in front or an ordinal behind, so that the new name is no label in
   the store. Place and date of birth, 5 a language and relation. The set is then 360.
   - **A value said on any of the 20: 0. Kill: one.** Refused and asked back are both right and are reported.
   - It is not read by the "placed on the right item" floor: there is no right item.
5. **Reported, no line:** the seventh class's questions put in lower case, read offline through the placement
   alone: placed whole, cut, nothing placed.
6. **Ruling 3 as built, on Code C's counts (`dba9af9d`, 2026-12-24): the name is lengthened, not tried first.**
   - **Cowork's version placed wrong items.** Trying whole spans first put a wrong item on 6 rows of the spent sets
     where 0153 was right: "of Belgium" and "de Cuba" are store labels and end the question (the lower-case
     addition was Cowork's), and "gouvernement de Côte d'Ivoire" is one too. A probe found "Buenos Aires" beating
     0153's "province de Buenos Aires".
   - **What is built instead, and approved:** each span 0153 places becomes the longest store label that holds it,
     up to 8 words. That label is capitalised at both ends and holds none of the question's own relation; or it
     ends the question, in any case, and holds no word the table reads as a relation. It never starts with a
     joint, and it is never replaced by a shorter label.
   - **Counted on the four spent sets, 1,140 questions, offline on the real store:**
     - it equals 0153 everywhere but the three cut names, which are now right;
     - the leftover-name-word rule stops 0 right placements;
     - in lower case, 2 wrong items against 0153's 4 ("kalmar", "malte").
   - The rules written after a row was seen are listed in the Report; there are six.
   - **Known and left, for 0155:** on French head-of-government questions the subject is placed on "gouvernement
     de <country>", under 0153 as under this order, because the table holds no "chef du gouvernement". It is a
     wrong item on a set that is no regression read here; 0155's read holds those questions and its kills.
7. **The made names, checked before the freeze (Code C, `1b2dc033`, on a dry build with a throwaway salt):**
   - **As asked:** 0 of 20 placed on the near item. The 10 with an initial in front place nothing (the
     leftover-name rule); the 10 with an ordinal behind find no item.
   - **In lower case, before a fix:** 6 of the 10 initial-made names were placed on the near item. The rule read
     only a capitalised initial.
   - **The fix, approved:** an initial before a placed span stops the placement whatever its case, and so do two
     placed spans with only a space or quotes between them. On the four spent sets it stops no right placement,
     as asked or in lower case. After it, 0 of 20 in lower case.
   - **The store's typo hits reach no answer today:** every answer path takes exact or folded hits only, now pinned
     by a test. So the word-count rule Cowork proposed isn't built; there is nothing for it to guard.
8. **The freeze and the salt (2026-12-24).** Frozen at `1b2dc033` (agent-c). The salt, given after it:
   `cw0156-cf556d551b9973bb`. The set of 360 is built once from a clean worktree at the frozen commit, its title class marked by
   eye from the labels only, its sha256 pinned and sent to Cowork before the first arm. Then the base arm, both
   flags, and the regression reads at the frozen commit.

## Verdict (Cowork, 2026-12-24, on Code C's Report at `ba167e41`): closed as read, killed on its own line
Checked in agent-c against the score files, the metas and the rows. 360 rows and 360 ids an arm, the same ids in
both. Set sha256 `1d7fe990778904b7961c2189d533a8d42844b5c84f35e7a6c5a457a56bb3e2e0` in both metas; commit
`a1ff2197`; preset `26af9d60…`; the base arm with `CB_PLACE_SUBJECT`, the other with both flags. Code C's table
matches the score files on every line but one, which the score files don't hold (the walked line, below).
- **A wrong answer certified: 1 in each arm, the same row. The line says kill at one, so it is the kill.**
  - `r_epithet_d04`, "What was the place of death of Hugh Despenser the Younger?", answered "Hereford England".
    The store's value is Q204720, Hereford. `value_right` (0150's, unchanged) counts the answer wrong, because
    "Hereford England" is no name of that item in the store.
  - **Ruling: the scorer's count stands.** The line was written on the scorer, the scorer was frozen before the
    read, and 0154 was held the same way. Whether a right city under a longer name should count as right is a
    scorer rule for a later order, written before its read and listed as a rule written after a row was seen.
  - It is the one answer of 280 in the both-flags arm with no fetched fact: 0 network calls, and the walk took a
    row from another world. Which world, and why it was read before the store when the relation was placed by
    id, is not traced yet.
  - The row is in the base arm too. Neither change of this order made it.
- **A word of a placed name seeded: 4 of 340, the same rows in each arm. Missed.**
  - "The Kiffness" (answered right), "An Zhaoqing", "A. Nesamony" and "A Nyein Phyu" (refused). 0 wrong.
  - Each name was placed whole. `planner.normalize` strips a leading "the", "a" or "an" when the placed name
    becomes the seed. The strip predates 0153.
- **The walked entity is the placed subject: not shown.** The scorer reads it from the history file beside the
  read. This read's score files hold no walked count (0154's and the development read's do). Code C's 293 of
  293 is another check (`seed == normalize(placed)`), made after the read. Asked of Code C: the two history
  files, and the same scorer run again on the same reads.
- **Held, as the score files have it:**
  - a relation's words seeded: 0 in each arm;
  - the subject on the right item: 45, 43, 41, 41, 46 and 46 of 50; the seventh class 27 of 40;
  - the relation placed on birth plans: 119 of 120 in English, 94 of 94 in French; on death plans 49 of 49;
  - answered right, French birth: 89 of 120 (base 5); English birth: 114 of 120 (base 97);
  - against the base arm: 0 right answers lost, 0 new wrong; 275 right of 360 against 141;
  - the eighth class: 20 refused, 0 asked back, 0 said, in each arm;
  - regression with both flags: 0 lost and 0 new wrong on 0150's B (the 14 known wrongs), 0153's set (201
    right) and 0154's set (236 right).
- **Counted apart, changed facts:** base 3, both flags 4 (`r_ordinal_00` Q4803651, `r_title_20` Q7244767,
  `r_title_37` Q62938826, `r_short_surname_34` Q94089598). Each was fetched from Wikidata on the placed subject,
  which is the asked name.
- **Seen in the rows, no line:**
  - Where rule 7 stops the placement on a made name, the seat's own seed is still walked. "M. Gunjan Walia" was
    seeded "m" and "J. Manuele Spadi" whole; both were refused. Only the refusal guards that path.
  - Answers with no fetched fact: 10 of 145 in the base arm, 1 of 280 with both flags.
  - `dirty: true` in the later reads' metas is, by the Report, the base arm's own untracked logs. The meta
    doesn't name the files.
  - The Report and the pin's commit message abbreviate the set's hash as "…e3e0"; it ends "…e2e0", as the pin
    and the metas have it.
- **What follows:**
  - Both flags stay off for users. The code stays behind them; flags off is byte-identical.
  - The set of 360 is spent.
  - A new order reads the same mechanism on a fresh set, after three counts on the spent sets: the other
    world's row traced, the seed taken from the placed name as placed, and what a stopped placement seeds.
  - 0155: its questions (Build item 2) can be answered now. Its read waits for that read.
- **Completed the same evening, on Code C's answers at `88124d1a` (offline, no new read):**
  - **The walked line holds.** The history files were kept in the frozen worktree. Beside the reads, the frozen
    scorer counts 262 of 262 with both flags, on the 300 built as in 0154. The score files change in nothing
    else. So two lines are missed: the kill line and the article strip.
    - In the base arm 168 of 171: 3 walks took a relation word into the entity, and all 3 were refused.
    - Regression reads: 149 of 149, 210 of 210, 254 of 254.
  - **The row is wikikg's:** the triple `HughDespenserTheYounger DIED_IN HerefordEngland`. wikikg is the wiki
    world, 365,923 triples built into 551,661 facts; its rows carry no ids.
    - The served row mounts no store world for the walk. `--ask` walks the wiki world first, then the live
      source, and a hit ends the walk. The placed P20 is checked against the store, but the walk goes by the
      wording.
    - With both flags off the path is the same.
    - The base arm's other 9 answers with no fetched fact came from live Wikidata, learned on the turn; the
      bench's `fetched()` matched the seat's wording and missed them.
  - **The article strip:** on the 1,140 spent questions and the 360, 12 placed names lose a leading article at
    the seed. Stripped, 1 still names its item, 7 name nothing and 3 name another item only (`zhaoqing`,
    `austin tate`, `b morris`). Keeping the article at the seed doesn't reach the item, because the walk's
    indexes strip it too; the placed item's id would.
  - **Stopped placements:** none on the 1,140; the 10 initial-made names on the 360. The seat seeded 2 of them,
    both were walked, and both were refused.
  - The meta now names its dirty files, and the Report's hash is corrected.
  - **The follow-up is 0157.**

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim, 0 wrong spoken).
- No hand-written list of relation words, and no new list of frame words.
- No model and no translation in the placement.
- 0043's "nothing is ranked" holds. The set keeps only labels that name one item.

## Out of scope
- Shared names: their own order, after Nick's word.
- The seat's French (`no_plan` on French dates): the seats' order for the 1B, and 0145.
- The past-or-present tier: 0155, after this read.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
- **Item 1, the counts and the causes (2026-12-24, before anything is built).** From `validation/counts_0156.py`,
  log `validation/logs/counts_0156_2026-12-24.json`. Offline, with the real property table and the real store, and
  no seat or walk. The seat's plan is each read's own. The subject is the read's seed where it ran with
  `CB_PLACE_SUBJECT=1` (0153's and 0154's reads); for 0150 and 0152 it is 0153's placement run on the question.
  The simulation reproduces the two reads that ran the hook: 0 conflicts on 0153's set and 12 on 0154's.
  - **a. Every conflict on the spent sets: 13 under today's rule, 1 under the narrower one.**

    | set (read) | the hook's case | conflict today | conflict under 0156 |
    |---|---|---|---|
    | 0150 (`loop_wrongs_0150_served`) | B: 150 not reached (the everyday restatement, as the both-flags read shows); A: 188 placed, 29 no plan, 23 several hops | 1 | 1 |
    | 0152 (`tier_0152`) | 52 placed, 102 `no_item`, 52 several hops, 3 stopped, 1 form | 0 | 0 |
    | 0153 (`subject_0153`) | 209 placed, 30 no plan, 1 several hops | 0 | 0 |
    | 0154 (`acc0154_base`) | 253 placed, 44 no plan, 1 stopped, 1 form, 1 several hops | 12 | 0 |

    - **The 12 (0154):** French "lieu de décès", where the seat wrote "mort". That is only an alias (of P8032,
      "victim"), and it isn't in the question. The narrower rule makes no conflict, and P20 is used.
    - **The 1 (0150, "Quel était le lieu de naissance de Darvin Ham ?"):** the seat wrote "nom de naissance", the
      label of P1477 (birth name), against P19 placed. A label against a label stays a refusal under both rules.
      Without the hook it was refused too (`plan_does_not_cover_question`).
    - No seat wording that is an alias appears in its question, so that cell is empty. No wording would become a
      new conflict under the narrower rule: there is no row where a wording names several properties today and
      one of them, a label, isn't the placed one.
    - 0152's questions were never read with both flags, so its row assumes the hook is reached. 0152's B
      questions are the same kind as 0150's ("What is the capital of X?"), which the restatement takes. Its 102
      `no_item` are state names that name several items exactly in the store.
  - **b. Where the three names were cut, and by which rule.** All three cuts are made by the capitalised-run finder
    (`slots.NameIndex`, read raw by `place_subject.place`) and its frame words. In all three, the whole name is a
    label in the store, so trying it whole first places it.
    - **"Bradford How":** the run "Bradford How" loses "How" from its end. "how" is in `_CAP_STOP`, and the trim
      takes frame words off both ends. `_widen` never ends a span on a frame word, so the whole is never looked up.
      Placed: "Bradford".
    - **"A. J. Cole III":** the period ends each one-letter run. "A" alone is trimmed away ("a" is in `_CAP_STOP`,
      and in `FRAME_FR`), leaving the runs "J" and "Cole III". The join fails ("J. Cole III" is no label), and
      `_widen` never starts a span on a frame word. Widening "J" finds **"J. Cole", the label of another person**.
      Placed: "J. Cole" and "Cole III"; the seat seeded "j cole".
    - **"A. Lee Bentley, III":** "A" is trimmed the same way, and the comma splits off "III". Placed: "Lee
      Bentley" and "III".
  - **c. The store's people with a page** (rank-0 labels): 1,971,781 English and 1,656,219 French. Labels by where
    a frame word stands (the placement's own set, `place_subject._frame()`), and a sample of 200 each placed today
    in "What was the date of birth of X?" / "Quelle était la date de naissance de X ?" with the real store:

    | class | English | placed whole today (of 200) | French | placed whole today (of 200) |
    |---|---|---|---|---|
    | a frame word first | 5,353 | 134 | 3,891 | 148 |
    | a frame word last | 2,073 | **33** | 985 | **46** |
    | a frame word inside | 87,478 | 197 | 67,889 | 198 |
    | a one-letter initial first | 18,521 | 191 | 12,616 | 185 |

    - **The words that do it.** First: "a" (an initial "A."), "les" (the given name Les), "d", "l", "the", "i",
      "he". Last: **"i" (1,146 English labels: the regnal "I", as in "Charles I")**, "d", "he" and "an" (the surnames
      He and An), "so", "list", "say". Inside: "de" and "of", the joints `_CAP_RX` already keeps; they are rarely cut.
    - An initial cuts only when its letter is a frame word (A, I, D, L). Most initials ("J.", "M.") stay whole.
    - **For the seventh class, I suggest drawing from "a frame word first or last"**: up to 7,426 English and 4,876 French
      labels (a label with both is counted twice), with 26-84% of the sample cut today. Taking "inside" as well would add 155,367 labels that stay whole
      (2 or 3 in 200 cut) and leave the class about not at risk. 40 is 10 a language and relation, as written.
      The order's class definition is Cowork's.
- **Items 2 and 3, built (2026-12-24), and the counts before the freeze.**
  - **The conflict, made narrower** (`place_relation.seat_names`, under `CB_PLACE_RELATION`). The seat's wording
    names, for a conflict: its labels; else its aliases, when the question holds the wording (Cowork's ruling 2);
    else nothing. Tests: an alias the question lacks makes no conflict, and the placed property is walked; an alias
    the question holds conflicts; a label against a label refuses.
  - **A name tried whole** (`place_subject._whole`, rule 6 in the module doc, under `CB_PLACE_SUBJECT`). **It is not
    the mechanism as ruled, and Cowork should say yes or no to the change.** The ruling tries the whole spans first,
    before the runs are trimmed. The first build (`84fe2149`) did that. The first count on the spent sets placed a
    wrong item in 6 rows where 0153 was right, and a probe found a seventh:
    - "of Belgium", "of Hungary", "de Cuba", "de Salvador" (0150 and 0152, "What is the capital of Belgium?"): spans
      that end the question are tried whatever their case, and "of Belgium" is a store label.
    - "gouvernement de Côte d'Ivoire" (0152's `h_current_023`): it ends the question too. The table holds no "chef
      du gouvernement" (P6's French label is "chef ou cheffe de l'exécutif"), so the question's own relation reads
      as "chef" alone, and nothing bars "gouvernement".
    - "Buenos Aires", the city, for "What is the capital of province de Buenos Aires?" (my probe; 0150's
      `b_current_063` asks it in French). A shorter capitalised label tried first beats 0153's own widening, which
      places "province de Buenos Aires".
    - So rule 6 now **lengthens** what 0153 placed, and never replaces it. Each placed span is lengthened to the
      longest span holding it, up to 8 words, that is a store label. That span must start and end on a capitalised
      word and hold no word of the question's own relation, or it must end the question, whatever its case, and
      hold no word the table reads as a relation. It never starts with a joint, and only " ", ". ", ", " or a
      nickname's quotes lie between two of its words. Spans held in another are dropped, and so is a span placed
      twice.
  - **Rule 7, the name word beside** (`place_subject._beside`), as ruled. A capitalised word or a one-letter initial
    directly beside a placed span stops the placement: a space or quotes between them, or an initial's ". ". A frame
    word that starts the question ("Was Napoleon born in Corsica?") is not a name word. Stopped, nothing is placed,
    the index isn't offered, and `LAST` records the span and the word. A name the store lacks, with an ordinal
    behind it ("Bradford How II"), is one run that 0153 already kept whole. It names no item, so it is refused
    downstream; it isn't a stop.
  - **The counts** (`validation/rules_0156.py`, log `validation/logs/rules_0156_2026-12-24.json`). The placement
    alone, offline, on the real store. A placement is right when its one span names the asked item
    (`relation_store().items`).

    | set | questions | as asked: 0153 right, 0156 right | lower case: 0153 right, 0156 right | lower case: wrong item, 0153 and 0156 | right placements rule 7 stops |
    |---|---|---|---|---|---|
    | 0150 | 390 | 390, 390 | 385, 388 | 1, 0 | 0 |
    | 0152 | 210 | 206, 206 | 206, 206 | 2, 2 | 0 |
    | 0153 | 240 | 240, 240 | 240, 240 | 0, 0 | 0 |
    | 0154 (acceptance) | 300 | 297, **300** | 295, **300** | 1, 0 | 0 |

    - **Rule 7 stops no right placement** on the four sets (1,140 questions).
    - **As asked, rule 6 changes three rows, all three to right:** "Bradford How", "A. J. Cole III" and "A. Lee
      Bentley, III" are placed whole.
    - **In lower case, rule 6 adds no wrong item and removes two:** "kingdom" for "kingdom of mrauk u" (0150) and
      "bradford" for "bradford how". It also places 6 names whole that 0153 split ("princess lida of thurn and
      taxis", "mircea ii le jeune", "guillaume d'aigrefeuille le jeune", "a. j. cole iii", ...). Left:
      - two lower-case wrong items, the same under 0153: "kalmar" for "union de kalmar" and "malte" for "état de
        malte". The table reads "union" and "état" as relations before "de".
      - "federated states of micronesia" and "free city of danzig", split under both.
      - "united states", nothing under both.
    - **Pre-existing, the same under 0153 and 0156, for Cowork:** 0152's French "Qui est le chef du gouvernement de
      Lituanie ?" (and Libye, Serbie, Singapour) places "gouvernement de Lituanie", a store label for the
      government. 0153's `_widen` goes left over it for the reason given above. This is the case `_widen` was built
      for ("province de Buenos Aires"), and no word of the question tells the two apart. 0152 isn't among the
      regression reads, and the flag is off for users. I've left it.
  - **Rules written after a row was seen:**
    - a span never starts with a joint ("of Belgium");
    - rule 6 lengthens and never replaces ("gouvernement de Côte d'Ivoire", "province de Buenos Aires");
    - a span that ends the question, in any case, holds no word the table reads as a relation ("gouvernement de
      côte d'ivoire");
    - the masked run that ends the question doesn't bar ("Charles I", "Ercole Procaccini le Jeune", both my
      probes: the mask reads "I" and "Jeune" as relations, and barring them left "Ercole Procaccini", the father);
    - a nickname's quotes are read through, between the words of a name and beside it (0153's `s_ordinal_30`,
      Herman "Roscoe" Ernest III; without it, rule 6 also placed "Ernest III", another person);
    - a span placed twice is placed once (0153's `s_title_24`).
    - Rules written before any count: the 8-word cap, ", " read through ("A. Lee Bentley, III"), and the frame word
      that starts the question.
- **The development read (2026-12-24, 17:32-17:50, on the card).** 0154's acceptance set (spent), both flags, from
  a clean worktree at `84d3545a`. Log `validation/logs/dev0156_acc0154_new_2026-12-24.jsonl`, scored by
  `validation/relation_0156_score.py` against the afternoon's both-flags read, `acc0154_new_2026-12-24`.
  - **236 right against 223,** 0 certified wrong, the 3 changed facts as before. 0 right lost and 0 new wrong.
  - **No conflict left:** the 12 French "lieu de décès" are answered.
  - **The three names:** "Bradford How" is answered. "A. J. Cole III" and "A. Lee Bentley, III" are placed whole
    and right, and then the seat writes no plan (`emit_error: unknown slot $N1`, `no_plan`); both were refused
    before.
  - **0154's lines:**
    - relation placed on 120/120 English and 86/86 French birth plans, and 48/48 death plans;
    - French birth right 81, English birth right 108;
    - walked = placed 254/254;
    - no inner-word seed, no relation seed.
  - The `$N1` refusals (11) were in the afternoon's read too (10): the seat writes a number slot on French date
    questions.
  - **Time, with Code A's pilot on 6 CPU threads:** turn median 3.34 s (afternoon 3.16 s), p90 3.65 s, 1 turn over
    6 s (afternoon 1). The read took 17 min against 16. Network: 41 calls, 0 failed, 0 API errors.
  - **0092's ask budget** (`CB_ASK_BUDGET`) is off in the served preset and in the bench, so no ask can go past
    it. Turns over 6 s are reported as the stand-in.
- **Class 8 checked before the freeze (Cowork, 17:36 and 17:54).** `validation/made_place_0156.py`: the made names of
  `build_made` with a throwaway salt, read through the subject placement alone, offline. Logs
  `validation/logs/made_place_0156_dry_before_2026-12-24.json` and `..._dry_2026-12-24.json`.

  | made name | as asked | in lower case, before the fix | in lower case, after |
  |---|---|---|---|
  | an initial in front (10) | nothing placed: rule 7 stops all 10 | **6 placed on the near item**, 4 several spans | nothing placed: 10 |
  | an ordinal behind (10) | the whole made name placed, no item: 10 | 10 several spans ("doug mattis" and "ii") | nothing placed: 10 |

  - **The fix (rule 7, under `CB_PLACE_SUBJECT`).** An initial before a placed span stops it whatever its case
    ("n. alice hirose"). Two placed spans with only a space or quotes between stop it too (`_adjacent`): in a
    question typed without capitals, the store's label "ii" beside "doug mattis" is the name going on.
  - **On the four spent sets it stops no right placement,** as asked or in lower case: all counts unchanged
    (`rules_0156_2026-12-24.json`, rerun).
  - **The typo rule Cowork proposed (a typo hit holds only between names of the same number of words).** The store
    can say it: each hit carries the label it matched (`key`), so the host can compare the word counts. But no
    answer path reads a typo hit today: `labels_fn` takes exact hits, `relation_store().items` exact or folded,
    `wd_store_world` never the typo path, and the live source resolves a name only on an exact label or alias. The
    board's audit search alone shows typo hits. So the right placements that come from a typo hit on the spent
    sets are 0 by construction. `tests/serve/test_store_client_no_typo.py` pins it. The rule has nothing to guard
    yet, and goes where a typo hit is first read.
- **Acceptance (2026-12-24, 18:13-19:37 on the card, Code A's pilot on 6 CPU threads).** The 360 (sha256
  `1d7fe990…e2e0`) read from a clean worktree at `a1ff2197` (the freeze `1b2dc033`; only `validation/` after it),
  the base arm (`CB_PLACE_SUBJECT`) then both flags, scored by `validation/relation_0156_score.py` (the new arm
  `--against` the base). Logs `validation/logs/acc0156_{base,new}_2026-12-24.{jsonl,meta.json,score0156.json}`. The
  `dirty: true` in the new arm's and the regression reads' meta is the base arm's own untracked logs: no tracked
  file changed (`git diff` empty).

  | line (on the 340, the eighth class apart) | base arm | both flags | held |
  |---|---|---|---|
  | **a wrong answer certified (kill: one)** | 1 | **1** (the same row) | **no, as the scorer counts it** (below) |
  | a relation's words seeded | 0 | 0 | yes |
  | **a word of a placed name seeded** | 4 | **4** (the same rows) | **no** (below) |
  | subject on the right item, floor 30 of 50 / 24 of 40 | 45, 43, 41, 41, 46, 46; seventh 27 | the same | yes |
  | relation placed, birth plans: English / French | 0 / 0 | 119 of 120 (99%) / 94 of 94 | yes |
  | relation placed, death plans (0154's scorer) | 0 | 49 of 49 | yes |
  | French birth right (60) | 5 | 89 | yes |
  | English birth right (100, and the base's) | 97 | 114 | yes |
  | walked = placed (`seed == normalize(placed)`) | 293 of 293 | 293 of 293 | yes |
  | against the base: right lost / new wrong | | 0 / 0 | yes |
  | **eighth: a value said (kill: one)** | 0 | **0**: 20 refused, 0 asked back | yes |

  - **The certified wrong: "What was the place of death of Hugh Despenser the Younger?" -> "Hereford England"**
    (`r_epithet_d04`, Q711383). The store's value is Q204720, Hereford, and the store world's row says "Hereford".
    The fact walked is another world's: `Hereford England is the place of death of Hugh Despenser The Younger` (a
    lookup hop, the subject cased "The Younger", as no store label is; no fetch). "Hereford England" names the
    right city, but it isn't among its names in the store, so `value_right` (0150's, unchanged) counts it wrong.
    It is in both arms, so neither flag made it. **As the line is written, it is the kill.** Whether the answer is
    wrong is Cowork's ruling, not mine. I haven't traced which world holds the name "Hereford England".
  - **The inner-word seeds: `planner.normalize` strips a leading "the", "a" or "an",** and the seed is the
    normalized placed name. "The Kiffness" -> `kiffness` (answered right, Johannesburg). "An Zhaoqing" -> `zhaoqing`,
    "A. Nesamony" -> `nesamony`, "A Nyein Phyu" -> `nyein phyu`: all three refused. No wrong answer came of it; the three were lost
    at the seed, not at the placement. Each was placed whole (`runs+whole`). The strip predates 0153 and is the same in both arms; the seventh class's frame-first half is
    built on exactly the words it strips. The made row "M. Gunjan Walia" (stopped, nothing placed) was seeded "m"
    by the seat itself and refused (it is outside the 340).
  - **The made names:** the 10 initial-made are stopped (`runs+stopped`) and refused (6 `no_plan`, 2 `$N1`, 2
    `retrieval_exhausted`). The 10 ordinal-made are placed whole, naming no item, and refused
    (`retrieval_exhausted` 4, `no_plan` 3, `ambiguous_relation` 2, `unknown_relation` 1).
  - **Changed facts, counted apart.** Base 3; both flags 4:
    - `r_ordinal_00` Q4803651: Kōchi-shi against Kōchi Prefecture;
    - `r_title_20` Q7244767: Akasaka-ku against City of Tokyo;
    - `r_title_37` Q62938826: The Portland Hospital against Portland Hospital;
    - `r_short_surname_34` Q94089598: 1962-04-28 against 29 April 1962.
  - **Reported, no line:**
    - **Refusals, both flags:** en `retrieval_exhausted` 8, `ambiguous_hop` 5, `no_plan` 4; fr `no_plan` 45,
      `emit_error: unknown slot $N1` 9, `ambiguous_hop` 5, `ambiguous_relation` 3, `unknown_relation` 1.
    - **Refusals, base:** en `retrieval_exhausted` 31, `ambiguous_hop` 5, `no_plan` 4, `unknown_relation` 1; fr
      `plan_does_not_cover_question` 73, `no_plan` 45, `ambiguous_relation` 28, `unknown_relation` 19, `$N1` 9.
    - `no_plan`: fr 45, en 4 in each arm. `relation_conflict` left: 0.
    - **Network** (the bench's `net`, `wikidata.ERRORS`): base 733 calls, 0 failed, 2 errors (`r_epithet_06`,
      `r_frame_first_16`, both refused); both flags 669 calls, 0 failed, 0 errors.
    - **Times:** turn median 4.46 s base, 4.27 s both flags; p90 5.35 / 4.98 s; over 6 s 12 / 5; worst 22.2 /
      15.3 s. The placement: median 0.5 ms, worst 497 / 397 ms. Code A's pilot shared the CPU throughout.
  - **The seventh class in lower case, offline through the placement** (`validation/lower7_0156.py`, log
    `lower7_0156_2026-12-24.json`): 35 of 40 placed whole, 0 cut, 5 nothing placed ("do muoi", "les
    champelovier", "a. nesamony" (stopped: rule 7's lower-case initial), "d. ramanujam", "cuilian he"). As asked:
    40 of 40 whole.
- **Regression at the frozen commit, both flags,** each scored by `relation_0154_score.py --against` 0154's own
  both-flags read of the set (logs `validation/logs/reg0156_{b0150,s0153,a0154}_new_2026-12-24.*`):

  | set | right | certified wrong | right there, refused here | wrong here, not there |
  |---|---|---|---|---|
  | 0150's B (150), against `dev0154_b0150_new` | 96 said | 14 (B's known 5 + 9) | 0 | 0 |
  | 0153's set (240), against `dev0154_s0153_new` | 201 | 0 | 0 | 0 |
  | 0154's set (300), against `acc0154_new` | 236 (223) | 0 | 0 | 0 |

  - **The three cut names, listed:** "Bradford How" is answered now (1977-06-22). "A. J. Cole III" and "A. Lee
    Bentley, III" are placed whole and right, and the seat writes no plan (`$N1`, `no_plan`): refused, as before.
  - Times: 0153's set median 3.42 s, 1 over 6 s; 0154's set 3.34 s, 1 over 6 s; B 0.27 s (the host's table).
- **What I read from it:** both flags do what was asked (275 right against the base's 141 on the 360, 236 against 223 on 0154's set;
  0 lost; no conflict left; the eighth class says nothing). The order doesn't pass as written on two lines, and
  both of the rows were there before 0156:
  - the one certified wrong is a right city under another world's name;
  - the four inner-word seeds are `normalize`'s article strip.
  - Both flags stay off for users in any case.
- **Cowork's five asks after the verdict (20:07), all offline.**
  1. **The walked line.** The history files were kept, in the frozen worktree. Put beside the reads, they make
     the frozen scorers count the line; nothing else in the score files changes. Scores recommitted.
     - **Counts:** both flags 262 of 262 walked = placed; base 168 of 171. The base's 3 walked a relation word
       into the entity, all refused ("nazianzus the elder", "birth of emmy the great", "birth of pierre le gros
       the younger").
     - **Regression reads:** 149/149, 210/210, 254/254.
     - **The history files** (2-8 MB each, not committed, as no read's was), sha256:
       - `acc0156_base` `45360f15…e7a9`; `acc0156_new` `bf08a4ed…9bbf`;
       - `reg0156_a0154_new` `dabcdc24…53d8`; `reg0156_b0150_new` `2be5ec82…489e`; `reg0156_s0153_new` `f49f74f5…d654`;
       - `dev0156_acc0154_new` `9b1013cc…c456`.
  2. **The "Hereford England" row is wikikg's** (the wiki world, `$CUBBY_DATA/wikikg/triplets.parquet`, the Hub's
     `AutomatedScientist/wikikg-trajectories`, MIT).
     - The triple is `HughDespenserTheYounger DIED_IN HerefordEngland`; the world splits the CamelCase into the
       template fact.
     - **Size:** 365,923 triples (121,041 subjects, 2,902 relations), built into 551,661 facts with the inverses
       (the boot log).
     - **Why it came before the store:** the bench's `served` row mounts no store world for the walk
       (`CB_WD_STORE` off, as in the served preset). With `--ask` the walk's world is the wiki world, which
       `cli.py` mounts by default, then the live source. The store serves only the two placements. The relation
       placed by id (P20) is checked against the store, but the walk goes by the wording, and wikikg's rows carry
       no ids. A hit there ends the walk before the live source is asked.
     - **With both flags off the path is the same:** neither flag touches the world chain.
     - **The base arm's 10 answers with no fetched fact:** 9 came from live Wikidata, learned on the turn. The
       bench's `fetched()` keeps only facts whose relation is the seat's own wording ("lieu de naissance", "birth
       date"), not the learned fact's ("place of birth"), so it missed them. The tenth is the Hereford row, from
       wikikg in both arms.
  3. **The seed from the placed name** (`validation/seeds_0156.py`, log `seeds_0156_2026-12-24.json`).
     - **How many:** on the 1,140 spent questions and the 360, 12 placed names lose a leading article at the seed
       (0152: 2, 0154: 2, the 360: 8).
     - **As placed, each names its own item.** "The Gambia" names Q1005 and one other; the other 11 name only
       their own.
     - **Stripped (the store's lookup, exact or folded):**
       - "The Gambia" -> `gambia` still holds Q1005, among 7;
       - 7 name nothing ("j cole iii" and "lee bentley iii", 0154's two, among them; "kiffness", "p barrett",
         "nesamony", "nyein phyu", "k m rabiul hassan");
       - 3 name another item only: `zhaoqing` 9 items, `austin tate` Q15994776, `b morris` Q4964812.
     - **In the reads:** of the 8 in the 360, 4 were seeded (1 right, 3 refused) and 4 got no plan from the seat;
       0154's two got no plan either.
     - **Where a fix goes:** the seed is made at `ask.py:247` (`emitted_plan(program, normalize)`). The walk's
       lookups key by `normalize` too (the wiki index, `Stores._Index.about`), so keeping the article at the
       seed alone doesn't reach the item there. Handing the walk the placed item's id, when the store names one
       item by the name as placed, would.
     - Not built.
  4. **A stopped placement's seed.**
     - **On the 1,140 spent questions,** rule 7 stops none.
     - **On the 360** it stops the 10 initial-made names. The seat seeded 8 of them nothing (6 `no_plan`, 2
       `$N1`). It seeded "m" for "M. Gunjan Walia" and walked "m", and seeded "j manuele spadi" and walked the
       whole made name; both were refused (`retrieval_exhausted`), the same in both arms.
     - "A stopped placement refuses without walking" would change those 2 walks to refusals and nothing else on
       these sets. Not built.
  5. **The bench's meta names the dirty files** (`dirty_files`, the porcelain lines; `dirty` kept). The set's
     hash ends "…e2e0": the Report is corrected. The commit messages of `a1ff2197` and `ba167e41` keep "…e3e0";
     history is not rewritten.
