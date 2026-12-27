# 0167 — A date written loosely is read at the precision it holds, and said with its doubt
status: in progress (Code C, 2026-12-26, 20:59); taker: Code C; next: the count (item 0, logs only), reported before anything is built
written: 2026-12-26 by Cowork · follows: 0164 (its 0b: "a later order") and 0163 (`doubt_007`) · hypothesis: none (the boot store's hygiene)

## Why
0164 stopped the wiki world from loading time values that do not parse: 147 of 7,468. Of those, 75 hold a 3 or 4
digit number. 0164's ruling 0b rejected them on purpose ("teaching a reader those forms would be a new rule, and it is
a later order"). This is that order.
- **Many of the 75 are real dates, written loosely.** Cowork's own reading of 0164's count file
  (`count_0164_2026-12-26.json`, "every non-date"), to be redone by the taker in item 0:
  - approximations, "c. 1836", "c.1290", "c. 464 BCE", "c. July 892": 29;
  - a word glued to the digits of a day, "Date18130119", "BirthDate19081225", "DeathDate19991121", "Date1213_1_18": 32;
  - a month glued to its day and year, "June111939", "December192013", "May12004": 4;
  - alternatives and ranges, "1527-04-04 or 1527-04-14", "1740-04-08/09", "1692/93", "May 22 or 28, 1887": 6;
  - an uncertain digit, "12 January 191?": 1;
  - no date at all, "CodeOfCanonLaw1917", "JinDynasty266420", "Year1997": 3.
- **What 0164 lost by rejecting them** (its Verdict, carried): Jalal ud-Din Khalji's "c. 1220" was the date 0163's
  doubt test used to see that the encyclopedia's subject may be another person. Without it, with 0163's and 0164's
  flags both on, 0163's doubt line reads 1 of 10 instead of 0.
- **What it brings:** a date written "c. 1220" or "Date18130119" is still a date. Cubby gives it at the precision it
  holds, says "around" when the source says "around", and never turns an approximate date into an exact one.
- **In plain words:** when a note says "born around 1220", Cubby says "around 1220", not "1220", and not nothing.

## Build (Code C)
0. **The count first, reported before anything is built.** On the 75 date-like values of 0164's count (no new read):
   the classes above, by relation, with the store's holding for each subject (one item, several, none). For each
   class, how many subjects are not in a spent set (0164's sets above all). Say where each class's precision would
   come from. Nothing is read.
1. **One reader of loose forms, behind 0164's rule.** A time value that 0164's reader rejects is read once more, by
   these forms only:
   - **a word glued to a full day** (eight digits, or year, month and day joined by `_`): that day, if it is a valid
     calendar day, at day precision. Four glued digits alone are not read (they can be a year inside a name);
   - **a month name glued to digits:** read only if exactly one split gives a valid day and year; otherwise not read;
   - **"c.", "ca.", "circa"** with a year, or a month and year, with or without BCE: that year (or month), marked
     approximate;
   - **alternatives ("or") and ranges ("/")**: the precision every alternative shares (the month for
     "1527-04-04 or 1527-04-14"), marked uncertain; if they share no year, not read;
   - **an uncertain digit ("191?")**: the decade, marked uncertain.
   - Anything else stays rejected, as in 0164. No list of values or subjects is written.
2. **The mark is kept and said.** A date read under item 1 carries its precision and its mark (approximate or
   uncertain) on the record. A reply that states it says so: "around 1220" / « vers 1220 »; for an uncertain date,
   the shared part only ("in April 1527" / « en avril 1527 »). Both languages, with a made case each.
3. **Where the worlds meet** (0163's check, when its flag is on): an approximate or uncertain value agrees with the
   store only where the store's date falls inside it at its precision. Otherwise it is a disagreement, and both are
   shown, as 0163 shows them. The doubt test reads these dates as it reads any other.
4. **Behind one new flag,** named by Code C, off for users, acting only where 0164's flag is on. The served preset
   does not change.
5. **Made cases first:** each form above read, a glued four-digit year not read, an ambiguous glued month not read,
   two alternatives with no shared year not read, an approximate year shown with its mark in each language, and an
   approximate year agreeing and disagreeing with a store date.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: an approximate or uncertain date stated as exact, one** (a reply without its mark, or at a finer precision
  than the value holds).
- **Kill: a wrong answer certified, one,** with truth as the store's Wikidata value at the precision of the answer.
- **Kill: a glued day read as another day than the digits write, one.**
- **The classes,** on the subjects of the 75 not in a spent set, asked for that date in 0162's wordings: each class
  answered with its mark or refused, at least the floor; the glued days with a store item answered right, at least
  the floor. Where a class is too small to split, it is read whole once and said so.
- **Regression row by row,** against the latest read of each set before this order: no right answer lost, no new
  wrong, every change listed by cause. **0163's set with the three flags on:** `doubt_007` refused again
  (`subject_in_doubt`), and 0163's doubt line back to 0 of 10.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Truth comes only from the store. No date is corrected, and no world is ranked (Nick's).
- A loose value is never made more exact than it is written. An alternative is never resolved to one of its options.
- Rules written after a row was seen are counted and listed.

## Out of scope
- Values with no digits (0164's other 72): they stay rejected.
- Place relations holding glued or mixed values ("Destruction Of Original Capital1541" under `DIED_IN`, found in
  0166): a hygiene order of its own.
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
