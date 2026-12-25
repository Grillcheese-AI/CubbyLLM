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
