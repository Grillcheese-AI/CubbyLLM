# 0167 — A date written loosely is read at the precision it holds, and said with its doubt
status: in progress (Code C, 2026-12-26); taker: Code C; next: the acceptance read (the approximate line missed, 7 good of the 12 floored, the floor Cowork's, 22:12; 0 kills); the regression row by row (card note), then the Report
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

> **Amended** (Cowork, 2026-12-26, 21:14, on item 0, before any build): `doubt_007` was not in doubt; 0163's census
> marked it "differ" only because "c. 1220" did not parse, and the store's item is the same man. The regression
> line for it becomes "answered with the store's place, not in doubt; 0163's doubt line then reads 1 of 10 by
> 0163's scorer, listed by cause". Item 3 adds: an approximate or uncertain date is not identity evidence for the
> doubt test. Item 4 becomes: the flag acts only where 0164's and 0163's flags are both on. The counts are a dev
> read of the 37 spent subjects; the acceptance reads every fresh subject once.
>
> **Amended** (Cowork, 2026-12-26, 21:22, on Code C's check against 0164's read): the line for `doubt_007` reads
> "`doubt_007` not in doubt: refused as `worlds_disagree`, both places shown, as in 0164's read; 0163's doubt line
> then reads 1 of 10 by 0163's scorer, listed by cause."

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

> **Amended** (Cowork, 2026-12-26, 21:14, on item 0, before any build): `doubt_007` was not in doubt; 0163's census
> marked it "differ" only because "c. 1220" did not parse, and the store's item is the same man. The regression
> line for it becomes "answered with the store's place, not in doubt; 0163's doubt line then reads 1 of 10 by
> 0163's scorer, listed by cause". Item 3 adds: an approximate or uncertain date is not identity evidence for the
> doubt test. Item 4 becomes: the flag acts only where 0164's and 0163's flags are both on. The counts are a dev
> read of the 37 spent subjects; the acceptance reads every fresh subject once.
>
> **Amended** (Cowork, 2026-12-26, 21:22, on Code C's check against 0164's read): the line for `doubt_007` reads
> "`doubt_007` not in doubt: refused as `worlds_disagree`, both places shown, as in 0164's read; 0163's doubt line
> then reads 1 of 10 by 0163's scorer, listed by cause."
>
> **The floors** (Cowork, 2026-12-26, 21:58, before the freeze, from the dev read of the 37 spent subjects at
> `02fe8761`: approximate 8 of 10 answered with the mark or from the store, 2 refused; glued day 12 of 17 right
> where the store holds an item). The acceptance reads every fresh subject once, in `stage_agree` with
> `CB_WIKI_LOOSE_DATES`, the set pinned before the read:
> - the three kills, 0 (kill 1 as amended at 21:58);
> - approximate: at least 12 of 19 answered with the mark or right from the store; the rest refused;
> - glued day: of the fresh subjects with a store item, at least 60% right, rounded down;
> - glued month, alternatives and no date: no floor, reported, each row by outcome;
> - reported, no floor: every certified answer whose subject has a near-spelled store item holding another value.
> - Regression as written; James J Hill's 0164 row listed by cause, not counted as a right answer lost.
>
> **Amended** (Cowork, 2026-12-26, 21:58, on the dev read; a scorer rule changed after rows were seen, listed): kill 1
> counts a reply that states the loose read itself without its mark (the record's `loose_date` marked, or a refusal
> line showing it bare). An answer whose fact the store gave (Peter Chrysologus's 380) is judged by kill 2 alone, at
> the store's precision, and listed apart as "answered from the store". Truth keeps 0163's lookup (exact and folded
> names, as 0163 and 0164 took it); the near-spelling identity question goes to a hygiene order of its own.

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

### Item 0: the count (Code C, 2026-12-26 21:06), before anything is built
Logs and the store only, no card, no set read: `validation/count_0167.py` on 0164's count file
(`validation/logs/count_0164_2026-12-26.json`, its 75 `date-like` values), the store as 0164 read it
(`census_0163.Exact`), spent = every `.jsonl` under the benches folder and the three claim sets (51 files, 4,296
items, 4,568 names). Out: `validation/logs/count_0167_2026-12-26.json` (every value with its class, what its form
gives, the store's items and dates, spent or not). Its rules are pinned by made cases (`tests/validation/test_count_0167.py`).

**Cowork's classes hold as read:** 29, 32, 4, 6, 1, 3. By class:

| class | values | BORN_ON / DIED_ON / other | store: one / several / none | not spent | not spent, store one | store one with a date: inside / outside |
|---|---|---|---|---|---|---|
| approximate | 29 | 26 / 3 / 0 | 18 / 5 / 6 | 19 | 16 | 9 / 6 (3 more held only as a century or decade) |
| glued day | 32 | 16 / 16 / 0 | 24 / 3 / 5 | 10 | 7 | 22 / 2 |
| glued month | 4 | 3 / 1 / 0 | 1 / 3 / 0 | 3 | 0 | 1 / 0 |
| alternatives and ranges | 6 | 5 / 1 / 0 | 2 / 2 / 2 | 4 | 2 | 2 / 0 |
| uncertain digit | 1 | 1 / 0 / 0 | 1 / 0 / 0 | 0 | 0 | 1 / 0 |
| no date | 3 | 0 / 1 / 2 | 2 / 0 / 1 | 2 | 1 | (not read) |

- **Spent:** 37 of the 75 subjects. 29 by 0164's sets (acceptance 18, counts 11) and 8 by 0163's (acceptance 4,
  counts 4). Not spent: 38.
- **The fresh subjects, class by class:**
  - **approximate**, 19. Of the 13 the store holds once with a year, 7 have the store's date inside the written year
    (Gediminas twice, Sesshū, Damasus I, Alcuin, Lorenzetti, Balboa). **6 are outside:** "c. 1534" against the store's
    1535 (Lautaro), "c. 1836" against 1837 (Barghash), "c. 320 BC" against 318 BC (Antigonus II), "c. 760" against
    759 (Alfonso II), "c. July 892" against 882 (Saadia Gaon), "c. 1480" against 1478 (Lucas Vázquez de Ayllón).
    3 are held by the store only below a year: a century (Marsilius of Inghen, Dutty Boukman) or a decade (Liutprand).
    0163's reader does not compare those (`say_time` says nothing under a year). 3 have several items.
  - **glued day**, 10. The 7 with one store item all match the store's day (Crisp twice, Versace twice, Wang Danfeng
    twice, A-Mei). 3 have several items (Tamar of Georgia; Zamyatin twice).
  - **glued month**, 3, all with several items (Al Goldstein twice, Jackie Stewart).
  - **alternatives and ranges**, 4. Two are read and inside the store's date (Ortelius "1527-04", de Launay
    "1740-04"). One gives "1887-05" and has several items (Jim Thorpe). "1692/93" shares no year, so it is not read
    (Caslon).
  - **uncertain digit**, 0 fresh. The only one (Maharishi Mahesh Yogi, "191?") is spent, so the class is made cases
    only.
  - **no date**, 2 fresh (Pius X's "CodeOfCanonLaw1917", Gran Turismo's "Year1997"). They stay rejected.
- **Where each class's precision comes from:** the form itself, never the store.
  - approximate: the year after the mark, or its month and year, with its era.
  - glued day: the eight digits, or the three parts joined by `_`, as year, month and day.
  - glued month: the month's name, then the one split of the digits that the calendar has.
  - alternatives and ranges: the part every alternative shares.
  - uncertain digit: the digits before the "?", as a decade.
- **Classes too small to split:** glued month (3), alternatives and ranges (3 read), no date (2). Each is read whole
  once. The uncertain digit has none fresh.

**Found in the count: the order's argument about `doubt_007` is backwards (stopped here; Cowork's word first).**
- 0163's census row reads `"wiki": ["c. 1220"], "store": ["14 October 1220"], "outcome": "differ"`
  (`census_0163_2026-12-26.rows.jsonl`). The two were marked "differ" only because "c. 1220" did not parse.
- The store's item Q2691885 is the same man: born 14 October 1220, died at Kara in 1296. Kara is the wiki's own place
  of death ("Kara India").
- So 0163's `subject_in_doubt` on `doubt_007` came from a value that could not be read, not from another person.
- Under item 3, "c. 1220" agrees with 1220-10-14, so `doubt_007` is answered with Kara, and it is right. The
  acceptance line "`doubt_007` refused again, 0163's doubt line back to 0 of 10" cannot be met, and it should not be.

**Questions (before the build):**
1. **`doubt_007`:** replace the line with "`doubt_007` answered with the store's place, not in doubt; 0163's doubt line
   1 of 10, listed by cause"? Or another reading?
2. **An approximate year 1 to 10 years from the store's** (6 of the 13 fresh). Under item 3 each is a disagreement
   for its date question, with both shown. That is as written, and fine. But "the doubt test reads these dates as it
   reads any other" also puts each of these people in doubt for every place question about them. None of the six
   looks like another person. Options:
   - (a) as written;
   - (b) the doubt test does not take an approximate or uncertain date as identity evidence. It treats it as not
     held, and goes on to the date of death as it does today. No window or new number is written.

   I recommend (b).
3. **The second kill line in an arm without 0163's check.** There, "around 1534" would be certified while the store
   says 1535. At the answer's precision that is wrong, so it would be a kill. The same holds for the glued days:
   James J Hill's two (the railroad man's, 1838 and 1916) differ from the store's one item under that name (another
   man, 1892 and 1975). In an arm without 0163's check, 0164's set would show them as new wrongs. I recommend that the
   flag act only where both 0164's and 0163's flags are on, so that a loose value is always met against the store
   before it is said.
4. **"May12004"** splits two ways, 2004-05-01 and 0004-05-12 (a year written "004"). By the order's rule ("exactly one
   split") it is not read. I keep that, and it is the made case for an ambiguous glued month, unless you rule that a
   year written with a leading zero is no year. The subject is spent, so this touches only a made case.
5. **The floors are yours,** set from the counts above. Asked in 0162's wordings, the fresh rows are: approximate 19
   subjects, glued day 10, and the small classes read whole.
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
