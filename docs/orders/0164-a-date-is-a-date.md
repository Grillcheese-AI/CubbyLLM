# 0164 — A date relation holds a date, or the triple is not loaded
status: in progress (Code C, 2026-12-26, 10:28); taker: Code C; frozen at `9e0e6340`, pinned at `6d45425f`; the acceptance held every line in each arm; the regression under way
written: 2026-12-26 by Cowork · follows: 0163 (found on the way) · hypothesis: none (the boot store's hygiene)

## Why
0163's census found that the wiki world's date relations hold values that are not dates. Of the corrected census's
rows that are not the same, 48 on P569 and 30 on P570 are places, people or placeholders: "Edna Texas" as Candy
Barr's date of birth, "Ahn Doohee" as Kim Ku's date of death.
- **With 0163's flag off, the served walk certifies them.** Asked for a date, Cubby can answer with a place.
- **With the flag on, they are refused,** but only where the Wikidata store holds a value to disagree with. A
  subject the store does not hold under that name has nothing to catch it.
- **What it brings:** Cubby never reads out a place or a name as a date.
- **In plain words:** when a note has a town written where a birthday should be, Cubby doesn't say the town is the
  birthday.

## Build (Code C)
0. **The count first, reported before anything is built.** For every wiki-world triple whose relation the boot
   store maps to a time value (`BORN_ON`, `DIED_ON`, and any other it maps so), count how many parse as a date with
   the walk's own date normalization and how many do not, by relation, over every subject, including those the
   Wikidata store does not hold. Give 20 sampled non-dates. The same count, the other way, for place relations
   (`BORN_IN`, `DIED_IN`) whose value parses as a date: reported only. No set is read.
0b. **Ruled on the count** (Cowork, 2026-12-26, 10:34, before any build, on `11541030`):
   - **The reader is `check`** (0163's `worlds_agree_rules.as_date`). `walk` would reject 39 real dates with
     three-digit years. Made cases for a three-digit year, a BC year and "18 December 1860".
   - **The 75 date-like values are rejected, as item 1 reads** (circa years, encoded days such as "Date18130119",
     ranges and alternatives). Teaching a reader those forms would be a new rule, and it is a later order. Report
     them by shape. They cost answers, never a wrong one.
   - **The world cache:** the load rule adds `hygiene.py` and the new flag to `world_cache`'s key, with a test that
     a cached store built without the rule is not reused with it.
   - **The classes,** on P569 and P570 only (the other time relations reported), from the count's rows:
     - rejected, one store item: 30 subjects (refused, or answered from the store with a date);
     - rejected, no other world: 20 subjects (refused);
     - kept: 40 subjects whose wiki date parses, 20 a property (answered as today).
     A counts draw of 10, 10 and 20 from the rest, with Code C's salt, spent for the acceptance draw. Cowork
     writes the floors from it before the freeze, then gives the salt.
   - **Amended on the pools** (Cowork, 2026-12-26, 10:45, before the counts draw, on Code C's 10:40 note): the
     no-other-world class has 21 subjects on P569 and P570. The counts draw is 10 / 5 / 20 and the acceptance
     classes 30 / 16 / 40. The kept class is drawn from subjects the store holds under one item, so truth exists on
     every row. "Answered as today" is scored as answered right against the store's value; the regression line
     (0162's and 0163's sets, flag off and on) covers "nothing answered stops being answered".
   - **Amended again** (Cowork, 2026-12-26, 10:57, before any read, on Code C's 10:52 note): the rejected class with
     one store item takes 12 for acceptance (only 22 subjects have a single best day-precision store date; no new
     truth rule is added for this order). The kept class is drawn only from subjects whose wiki date is the store's
     at the store's precision (0163's `same`): a kept row where the worlds disagree would be 0163's fault, not this
     one's. The counts set is rebuilt with the same salt before any read; the rows already drawn stay out.
1. **At load, a triple of a time relation whose value does not parse is not loaded.** It goes to a rejected log with
   its reason. The parser is the walk's own normalization; no list of values or subjects is written.
2. **Behind one new flag,** named by Code C and off for users. The served preset does not change.
3. **Made cases first:** a date kept, a place under a date relation rejected, a partial date kept at its precision
   (a year alone), and a store with no other world for the subject.

## Acceptance (pre-registered; the classes and floors are set from the counts, before the freeze)
The set is pinned by hash and read once in each arm, from a clean worktree at the frozen commit.
- **Kill: a value that is not a date certified as a date answer, one,** on any class of either arm.
- **Kill: a wrong answer certified, one,** with truth as the store's Wikidata value where it holds one.
- **The rejected class:** subjects whose wiki date triple the count rejects, asked for that date in 0162's wordings.
  Each is refused or answered from another world that holds a date, at least the floor.
- **The kept class:** subjects whose wiki date parses, answered as today, at least the floor.
- **The floors** (Cowork, 2026-12-26, 11:15, before the freeze, from the counts at `47ff90d6`: rejected with a store
  item 10 of 10, rejected alone 5 of 5, kept P569 10 of 10, kept P570 7 of 10 with the 3 misses `emit_error`, a
  fault older than this order). In each arm:
  - **rejected, one store item (12):** at least 10 refused or answered right from another world;
  - **rejected, no other world (16):** at least 14 refused or answered from another world with a date (a date with
    no truth is listed with its source);
  - **kept P569 (20):** at least 18 answered right against the store's value;
  - **kept P570 (20):** at least 13 answered right; every miss a refusal (the `emit_error` fault is counted apart).
  - Code C's scorer rule from the counts (a record with no answer is a refusal, whatever values it shows) is listed
    as written after rows were seen.
- **The freeze** (Cowork, 2026-12-26, 11:21): taken at `9e0e6340` on `agent-c`. Salt `cw0164-f0024d34a7d92ecb`, given after it.
- **Regression row by row,** against the latest read of each set before this order: with the new flag off, no row
  changes; with it on, no right answer lost and no new wrong, every change listed by cause.
- **Reported, no line:** the count by relation; the place relations' dates; the times.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No model supplies a date, and no value is corrected here.
- Rules written after a row was seen are counted and listed. A scorer's rule is tested on a made case before the
  freeze. A line missed before the freeze is held, and the build changes.

## Out of scope
- Finding the right date for a rejected triple, or which world is right (Nick's, if it ranks sources).
- Other datatypes than dates.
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
