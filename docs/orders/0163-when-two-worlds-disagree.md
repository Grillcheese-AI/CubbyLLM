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
1. **The check sits where the walk certifies.** When the value about to be certified for a subject and a property
   has another value in another world of the store, the turn does not certify one. It refuses with a reason of its
   own and shows both values, each with its world. This uses the same path as `ambiguous_hop`'s shown branches, so
   0162's ruling on `said()` holds: shown, never an answer, never a kill.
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
