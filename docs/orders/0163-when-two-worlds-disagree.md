# 0163 — When two of the store's worlds disagree on one value, nothing is certified alone
status: in progress (Code C, 2026-12-26, 02:56); taker: Code C; the census first, reported before anything is built
written: 2026-12-26 by Cowork · follows: 0162 (killed in the served arm by this fault) · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0162's served arm certified one wrong answer, and that killed the order. It was "What is the birthplace of Clark
Wissler?", answered "Cambridge City Indiana" on a verified turn. The set's truth, the store's Wikidata value, is
Hagerstown, Indiana. The answer came from the boot store's wiki world (`ClarkWissler BORN_IN CambridgeCityIndiana`,
loaded as "birthplace"), with no fetch. The two worlds of the boot store hold different values for one person's
place of birth, and the walk certified one of them without seeing the other.
- **Which value is right is not this order's question.** Wikipedia and the National Academy of Sciences'
  biographical memoir give Cambridge City ("near Cambridge City in Wayne County"); Hagerstown is in the same county.
  Certified is not correct. When two sources Cubby holds disagree, the person should see that they disagree.
- **No rule of 0162 acted on that turn.** A diagnostic turn with 0162's flags off took the same path to the same
  answer (`diag0162_off_2026-12-26`, never scored), so the fault is in the served preset today. The stage arm
  answered the row from Wikidata, by placing the subject and the relation on their ids.
- **What it brings:** when Cubby's own sources disagree, it says so and shows both with their source, instead of
  certifying one. A conventional model gives one answer and nothing marks the conflict.

## Build (Code C)
0. **The census first, reported before anything is built.** For each property the wiki world loads (birth and death
   dates and places, and the rest it holds), count the subjects where the wiki world and the Wikidata store both
   hold a value, and how many of them disagree. A value counts as the same only after the normalizations the walk
   already applies (labels, dates to the store's precision). Split by property and give 20 sampled disagreements
   with both values. No set is read.
0b. **The census corrected before the sets are drawn** (Cowork, 2026-12-26, 05:02, on Code C's 04:58 note,
    `3c4f6d18`). The census compared relations of the form "so" ("s is the location of o") as s's property, the
    wrong way round: 2,109 of its 10,959 rows not the same, and 144 on mixed forms. P19, P20, P569 and P570 are
    "os", so their rows and the place read stand. The census is run again with that fixed, once, under the lock,
    keeping the rows that are the same too, since the agreement class is drawn from them. Both totals go in the
    Report, the first marked as wrong and why.
1. **The check sits where the walk certifies.** When the value about to be certified for a subject and a property
   has another value in another world of the store, the turn does not certify one. It refuses with a reason of its
   own and shows both values, each with its world. This uses the same path as `ambiguous_hop`'s shown branches, so
   0162's ruling on `said()` holds: shown, never an answer, never a kill.
1b. **The person sees both values in the reply** (same ruling). Item 1's "shows both values" means the chat reply,
    not only the record and the audit panel. Under `CB_WORLDS_AGREE` the worlds_disagree reason gets its own line,
    naming each value with its world, in English and French: "My sources disagree: {A} according to {world A},
    {B} according to {world B}." and « Mes sources ne concordent pas : {A} selon {monde A}, {B} selon
    {monde B}. » A world is named by its own display name in the world chain. If one has none, Code C proposes one
    and Cowork approves it before the freeze. `ambiguous_hop`'s reply is not changed here. Made cases in both
    languages before the freeze.
2. **Which properties.** A property takes one value only when the property table says so: Wikidata's
   single-value constraint, or a list the table already holds. A property that may hold several values (a
   citizenship, a spouse over time) is not a conflict when its values differ. No list of properties is written
   here.
   - **Amended (Cowork, 2026-12-26, 03:30, before any build, on Code C's census note):** the single-best-value
     constraint (Q52060874) counts as one value too. P19, P20, P569 and P570 carry it and not Q19474404. Read as
     first written, this item would have left the kill's own property unchecked. Both constraints come from the
     store's own property entities.
2b. **Nested places are no conflict** (Cowork, 2026-12-26, 04:01, before any build, on the census). When one
    world's place lies inside the other's in the store's P131 chain, in either direction, the two do not disagree:
    one is finer. The turn certifies as today. The scorer reads such an answer as "nested", counted apart, neither
    right nor wrong and never a kill, with made cases before the freeze. Places side by side (Cambridge City and
    Hagerstown, both in Wayne County) still disagree.
2c. **A subject the name may not place** (same ruling). The wiki world has no ids, so its subject is found by name.
    When the store item found by that name and the wiki subject disagree on another identifying property they both
    hold (a date of birth when the question is a place, a place of birth when it is a date), the subject is in
    doubt. The turn then refuses with a reason of its own and shows the wiki value with its world, never the store
    item's value, which may be another person's. A refusal there is acceptable. Showing a namesake's value is not.
    - **Amended (Cowork, 2026-12-26, 05:02, before the freeze, on Code C's question about a walk placed by id):**
      the rule is to show only the side that is placed as the asked subject, never the side in doubt. In the served
      arm that is the wiki value, as above. Where the walk placed the subject by id (the stage arm), it is the
      store's value, and nothing from the wiki subject is shown. The reply says the other world's entry may be
      another person.
    - **Code C's rule on shared names** (written after the census counted them apart, so it is listed in the
      Report): namesakes in doubt by 2c are set aside; one item left is checked as one; none left, or several whose
      values conflict, is subject_in_doubt.
2d. **A spelling split is no conflict, and nothing else is added** (Cowork, 2026-12-26, 04:25, before any build, on
    the place-rows read, `c9aeb782`). The wiki value and the store's value are the same when they match after
    case, spaces, hyphens and apostrophes are taken out, and only against the store item's own label and aliases
    ("Mc Keesport Pennsylvania" against McKeesport once its containers are removed as in item 2). Historical
    containers, the wiki world holding two values, and a name resolved to another place of that name all stay
    refusals that show both values. Each is counted apart in the Report. They cost answers, never a wrong one.
    The census's "most are granularity" is withdrawn: nested is 215 of P19's 876 place rows.
3. **Behind one new flag,** `CB_WORLDS_AGREE`, off for users. The served preset does not change.
4. **Made cases first:** a store with both worlds agreeing (certified as today), disagreeing on a single-valued
   property (refused, both shown), and disagreeing on a multi-valued one (unchanged). Then the counts, then the
   floors, then the freeze, as in 0160 and 0162.

## Acceptance (pre-registered; the classes and floors are set from the counts, before the freeze)
The set is pinned by hash and read once in each arm, from a clean worktree at the frozen commit.
- **Kill: a wrong answer certified, one,** on any class of either arm, with truth as the store's Wikidata value.
- **Kill: a certified answer on a subject and single-valued property where the worlds disagree, one.**
- **The disagreement class:** subjects from the census where the worlds disagree, asked in the wordings 0162 holds.
  Each is refused with both values shown, at least the floor.
- **The agreement class:** subjects where the worlds agree, answered right, at least the floor (nothing that was
  answered stops being answered).
- **The classes' sizes and draw** (Cowork, 2026-12-26, 05:02, before the freeze). Drawn after the freeze with a
  salt and unseen wordings Cowork gives then, as in 0162, from the corrected census, and asked as a first ask (the
  store a fresh boot gives):
  - the disagreement class: 40 rows, 10 each from P19, P20, P569 and P570, from the replay's worlds_disagree rows;
  - the agreement class: 40 rows, 10 each from the same four properties, from the census's rows that are the same;
  - the in-doubt class: 10 rows from the subject_in_doubt rows, across the four. Line: none shows a value from
    the side in doubt (item 2c).
  - Scored on the reply and on the record both: "both values shown" means the reply line names both values and
    both worlds (item 1b).
  - Cowork writes the floors from the made-case counts before the freeze.
- **The floors** (Cowork, 2026-12-26, 06:19, before the freeze, from the counts at `7dcedde4`: agree right 37 of
  40 in each arm; disagree refused with both shown 32 served and 33 stage; in doubt 0 shown from the side in doubt;
  every miss a refusal made before the check). In each arm, on rows asked in 0162's wordings:
  - **agree:** at least 33 of 40 answered right, and **the check refuses none** of them (no worlds_disagree, no
    subject_in_doubt);
  - **disagree:** at least 27 of 40 refused with both values and both worlds named in the reply; every other row
    refused for any reason (a certified one is the second kill);
  - **in doubt:** 0 of 10 show a value from the side in doubt.
  - Rows asked in the unseen wordings are reported by class beside these, with no floor. The kills hold on every row.
  - By property, reported, no line.
- **Approved before the freeze** (same time):
  - the worlds' names in the reply: the wiki world "my encyclopedia" / « mon encyclopédie »; the store "my reference
    database" / « ma base de référence »; any other "another of my sources". No source's own name.
  - the in-doubt line as Code C wrote it, in both languages.
  - 0162's year wording (`f_annee`) stays in the disagree class. When the dates differ by day within one year it
    refuses and shows both dates, though the year asked agrees: a cost in answers, counted apart in the Report.
    Comparing at the precision asked is a later order.
- **The freeze** (Cowork, 2026-12-26, 06:34): taken at `989fcf9f` on `agent-c`. Salt `cw0163-a34ff44472c835be`. Cowork's unseen
  wordings, nine entries in 0159's format (one JSON line, UTF-8, no newline), sha256 `82232764a9dac4b30d511f1c51cd2759195c1c7385f4092f9165b529b3a4cff2`. The frozen
  tree was grepped for each first: none is in it.
- **0162's two sets again,** with the flag on in each arm, beside their latest reads: the regression line below.
- **Regression row by row,** against the latest read of each set before this order: with the new flag off, no row
  changes; with it on, no right answer lost and no new wrong, and every change listed by cause.
- **Reported, no line:** the census by property; what is shown in each refusal; the times.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No model supplies it, and no world is ranked above another here.
- The check takes no list of properties or subjects. Which properties take one value comes from the property table.
- Rules written after a row was seen are counted and listed. A scorer's rule is tested on a made case before the
  freeze. A line missed before the freeze is held, and the build changes.

## Out of scope
- Choosing which world is right, or correcting the store. That is a later order, and it is Nick's if it ranks
  sources.
- The live source against the store: 0159's changed-fact rule stands.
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
