# 0169 — A date is said at the precision the store holds, never finer
status: open; taker: Code A; next: the count, from the logs only
written: 2026-12-26 by Cowork · follows: 0167 (found on the way, its dev read) · hypothesis: none (the fetch path's dates)

## Why
0167's dev read found that, with 0167's flag off, Cubby certified "1101" as Dobrodeia of Kyiv's year of birth. The
Wikidata store holds that date at **century** precision (`timePrecision` 7, written `1101-01-01`): the 12th century.
- **The answer came through the store's fetch path** (`fetched` wikidata, placed by name), not through any flag of
  0163, 0164 or 0167. How often the path does this is not known.
- **Why it matters:** Wikidata writes a century, a decade or a year as a full date ("1101-01-01" for "12th century",
  "1950-01-01" for "1950s"). If the precision is dropped, Cubby says a day or a year that no source holds, certified.
  That is a wrong answer stated with confidence, the thing SERA exists to stop.
- **What it brings:** Cubby says "in the 12th century" when that is all that is known, and never invents the rest.
- **In plain words:** if the record only says "1100s", Cubby doesn't say "1101".

## Build (Code A)
0. **The count first, from the logs only** (no read, no card). Over every read since 0158: each certified date
   answer, its source (the store's fetch, the boot store, the wiki world), the precision its source held, and the
   precision of the reply. Count the replies finer than their source, by source and by precision (century, decade,
   year, month). Say where in the code the precision is read and where it is lost. Give 20 rows.
1. **One rule:** a date is said at its source's precision or coarser: a day, a month, a year, a decade ("the 1950s" /
   « les années 1950 »), a century ("the 12th century" / « le XIIe siècle »). Both languages.
2. **Truth at the store's precision:** the scorers that compare a date with the store compare at the store's
   precision, so a year inside a century counts as right only as the century.
3. **Flag or no flag:** if the count shows the precision is lost only in the reply's words, Cowork may rule the fix
   goes in without a flag (it turns a wrong into what the store holds). If it changes which answer is chosen, one new
   flag, off for users. Cowork rules on the count.
4. **Made cases first:** a century, a decade, a year, a month and a day from the store, each said at its precision in
   each language; a store date at century precision never said as a year.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a date said finer than its source holds it, one.**
- **Kill: a wrong answer certified, one,** with truth as the store's value at the store's precision.
- **The set:** subjects whose store date is at century, decade or year precision, and some at day precision, asked
  in 0162's wordings in both languages; each said at its precision or refused, at least the floor.
- **Regression row by row,** against the latest read of each set before this order: no right answer lost, no new
  wrong, every change listed by cause. A row that changes from a finer date to its true precision is listed as a
  change by the rule.
- **If it passes:** a flag, if any, stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No precision is guessed: it is the store's own.
- Rules written after a row was seen are counted and listed.

## Out of scope
- Near-spelled names taken as the same subject (0167's D. T. Suzuki row): a hygiene order of its own.
- Turning any flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
