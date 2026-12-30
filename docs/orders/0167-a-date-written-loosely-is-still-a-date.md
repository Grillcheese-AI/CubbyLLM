# 0167 — A date written loosely is read at the precision it holds, and said with its doubt
status: closed as read, not passed (accepted by Cowork, 2026-12-26 23:30): one line missed, approximate 7 of 12, the floor Cowork's error; 0 kills; glued days 7 of 7; the regression held (0 new wrong, 0 right lost); CB_WIKI_LOOSE_DATES stays off for users (turning it on is Nick's); taker: Code C; frozen at `8472c62b`, the set pinned there (sha256 `e88870bb5b51...`)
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

### Items 1 to 5, the dev read, the freeze, the acceptance and the regression (Code C, 2026-12-26 23:25)

- **Commits:** `4381b087` (in progress), `85345a1b` (item 0's count), `36984e98` (Cowork's 21:14 amendment),
  `9c8d699c` (items 1 to 5), `a32652a8` (the bench, the builder, the scorer), `02fe8761` (the dev reads), `8472c62b`
  (the freeze: Cowork's floors and 21:58 amendment, the scorer as amended, the set pinned), `acfd2e83` (the acceptance
  and its flag-off twin), `bd6096ca` (the regression), `63194dbd` (master merged in), `495ac1f1` (the French line,
  found after the read), and this Report's commit.
- **Files:**
  - `cubbyllm/worlds/wiki_loose_dates.py` (new, WIRED): item 1's reader (`read`), the world's table of reads
    (`table`, `entry`, `of_subject`), item 3's test (`kind`), item 2's words (`phrase`, `sentence`, `say`).
  - `cubbyllm/worlds/wiki_dates.py` (`split_loose`), `cubbyllm/worlds/wikikg.py` (the reads loaded at their precision;
    the flag in the cache's key), `cubbyllm/reasoning/worlds_agree.py` (item 3; the doubt test leaves a marked value
    out, Q2), `cubbyllm/reasoning/ask_memory.py` (the reply with its mark), `cubbyllm/reasoning/claim_turn.py` (a
    marked date is never confirmed as exact), `cubby_serve/build.py` (the boot line).
  - `validation/count_0167.py`, `validation/builders/loose_set_0167.py`, `validation/bench_0167.py`,
    `validation/score_0167.py`.
  - Every file under `cubbyllm/` and `cubby_serve/` stays under 300 lines and declares `__wiring__`. The flag is
    `CB_WIKI_LOOSE_DATES`, off by default, acting only where `CB_WIKI_DATES` and `CB_WORLDS_AGREE` are both on.
- **Tests:**
  - made cases: `tests/worlds/test_wiki_loose_dates_0167.py` (7), `tests/reasoning/test_loose_dates_said_0167.py`
    (10), `tests/validation/test_{count,bench,score}_0167.py` (5, 4, 12);
  - `tests/serve` and `tests/validation` after the bench was built: 1,234 passed, 21 skipped;
  - the full suite at `63194dbd` (master merged in), under the card's lock: 4,526 passed, 61 skipped (10 min);
  - after the fix `495ac1f1`: `tests/reasoning`, `tests/worlds`, `tests/speech` and the guards, 1,830 passed, 15 skipped.
- **Measured:**
  - **The dev read** (the 37 spent values, `stage_agree` with the flag,
    [`dev0167_spent_stage_agree_2026-12-26.jsonl`](../../validation/logs/dev0167_spent_stage_agree_2026-12-26.jsonl),
    its twin with the flag off `..._off_...`): 0 kills of kinds 2 and 3. One kill 1 by the first scorer's rule
    (Peter Chrysologus, the store's own "0380"), the same with the flag off, read as the rule's fault (Cowork,
    21:58). The counts by class are in the inbox note of 21:46; Cowork set the floors from them.
  - **The acceptance** (the 36 fresh rows, read once at the freeze `8472c62b`,
    [`acc0167_stage_agree_2026-12-26.jsonl`](../../validation/logs/acc0167_stage_agree_2026-12-26.jsonl), scored by
    the frozen scorer, [`...score.json`](../../validation/logs/acc0167_stage_agree_2026-12-26.score.json)):

    | line | floor | read | held |
    |---|---|---|---|
    | kill 1, a marked date stated as exact | 0 | 0 | yes |
    | kill 2, a wrong answer certified | 0 | 0 | yes |
    | kill 3, a glued day read as another day | 0 | 0 | yes |
    | approximate: with the mark or right from the store, the rest refused | 12 of 19 | 7 (4 with the mark, 3 from the store); 9 refused; 3 neither | **no** |
    | glued days with one store item, right | 4 of 7 (60%) | 7 of 7 | yes |
    | glued month | none | 3 refused (2 `subject_in_doubt`, 1 `no_plan`) | reported |
    | alternatives | none | 2 with the mark ("In April 1740.", "In April 1527."), 1 `subject_in_doubt`, 1 `retrieval_exhausted` ("1692/93": no shared year, not read) | reported |
    | no date | none | not asked: the two fresh values are under P571 and P580, which 0162's wordings do not ask | reported |
    | near spellings holding another value | none | 0 | reported |

    - **The approximate line is missed** and stays missed (Cowork, 22:12). The floor was Cowork's, set from the dev
      read, where the 6 answers with the mark were all of subjects with no store item; 16 of the 19 fresh ones have
      one. By item 0's count the line could reach 7 good, or 10 with the coarse three judged right.
    - **The 9 refused:** 4 `worlds_disagree` (each store year outside the wiki's "c. ...", item 3 as written),
      2 `ambiguous_hop` (Saadia, Antigonus II), 3 `subject_in_doubt` (several items).
    - **The 3 neither are order 0169's:** the store's coarse date said as a year (Boukman "1800" for the 18th century,
      Liutprand "0680" for the 680s, Marsilius "1335" for the 14th century), the same with the flag off.
  - **The twin** (the 36 rows with the flag off, `acc0167_stage_agree_off_2026-12-26.jsonl`): 19 rows change with
    the flag.
    - Three store answers become `worlds_disagree` (Alfonso II, Lucas Vazquez, Lautaro: right by the store, now
      refused with both shown, item 3).
    - Three glued days refused become right; two alternatives refused become "In April ...".
    - Alcuin 740 (the store's preferred value) becomes "Around 735." (735 is also the store's).
    - Gediminas's death "1341-12-01" (0169's month said as a day) becomes "Around 1341.".
    - Nine refusals change their reason to `subject_in_doubt`.
  - **The regression** (8 reads from the clean worktree at `8472c62b`, 22:11 to 23:07, compared by
    `regression_0166.py`, [`reg0167_a`](../../validation/logs/reg0167_a_2026-12-26.json) and
    [`reg0167_b`](../../validation/logs/reg0167_b_2026-12-26.json)):

    | set | read | against | rows | the same | moved | right lost | new wrong |
    |---|---|---|---|---|---|---|---|
    | 0163's acceptance | its flags + this one | `reg0166_on_w0163stage` | 142 | 139 | 3 (0165) | 0 | 0 |
    | 0166's acceptance | its flags + this one | `acc0166_stage_agree` | 100 | 100 | 0 | 0 | 0 |
    | 0166's counts | its flags + this one | `cnt0166_stage_agree` | 104 | 103 | 1 (0165) | 0 | 0 |
    | 0166's ask-back dev | its flags + this one | `dev0166_askback0150` | 7 | 7 | 0 | 0 | 0 |
    | 0164's acceptance | `stage_agree`, on | the same, off | 68 | 60 | 8 | 1, by your ruling not counted | 0 |
    | 0164's counts | `stage_agree`, on | the same, off | 35 | 33 | 2 | 0 | 0 |
    | 0164's acceptance | `stage_agree`, off | `acc0164_stage` | 68 | 67 | 1 (0165) | 0 | 0 |
    | 0164's counts | `stage_agree`, off | `cnt0164_stage` | 35 | 31 | 4 (0165) | 0 | 0 |

    - **"(0165)"** marks a refusal whose reason only changes, from `emit_error: unknown slot $N1` to
      `plan_wants_a_number_not_in_the_question`: 0165's `7c45e5e7`, under the freeze, not under those reads.
    - **0163's set:** `doubt_007` refused `worlds_disagree` as before; 0163's doubt line reads 1 of 10 by 0163's scorer.
      That scorer gives the same lines on both reads, its 3 old "kill" rows included (`disagree_P569_009`,
      `disagree_P570_004`, `disagree_P570_006`). Each is answered right by the set's truth, its wiki value no date or
      a glued day.
    - **0164's acceptance, on against off:** Hill's `rejected_store_007` (1892-09-20, the store's other man) becomes
      `subject_in_doubt`, listed by cause as Cowork ruled (21:58). 7 refusals become answers with no truth (no store
      item under an exact or folded name): "Around 645 BC.", "Around 1208.", "Around 1105.", "Around 464 BC.", "In
      June 1924.", 1912-06-21, 1969-06-16.
    - **0164's counts, on against off:** "Around 1090." (refused before), and Dobrodeia "1101" (0169's century said
      as a year) becomes "Around 1108." (inside the store's 12th century).
    - **Near spellings among the new answers:** Simon de Montfort's "Around 1208." matches his item Q310092; a second
      near item, Q303703, holds 1150 and 1165 (listed).
    - **Not read:** every other set (0147's claims, 0158, 0159, 0162's). Their latest reads lack 0163's or 0164's
      flag, and there this flag does nothing by its rule, as the made cases with those flags off pin.
- **Rules chosen without an order line** (listed, as the order asks):
  1. A store date coarser than the read agrees at the store's precision (0163's convention).
  2. In a claim turn a marked date is never confirmed as exact (`cant_confirm`, why `loose_date`).
  3. An uncertain digit ("191?") loads as the decade's first year (1910), at decade precision, said "in the 1910s".
  4. Years are written with four digits ("0380", "-0645").
  5. The date part is said as 0163's lines say it (a bare year under 1000, no "AD").
  6. Alternatives that share a full day are read with no mark.
  7. The set: one row per value (a birth and a death each asked); a fixed string orders the rows and picks each
     wording; a relation 0162's wordings do not ask is left out and listed.
  8. Written after the dev rows were seen (Cowork, 21:58): kill 1 as amended, "answered from the store", the
     near-spelling line, and store dates at century or decade precision judged at that precision.
- **Not verified here:**
  - the flag in the served arm: it acts on nothing there by its rule (made cases only);
  - the fetch path's precision fault (0169's) beyond the rows listed here: I did not count it across the store.
- **Found on the way:**
  - **For 0169** (Code A's): the store's fetch path says a date finer than the store holds it. Dobrodeia "1101" for
    the 12th century (dev twin), Boukman "1800", Liutprand "0680" and Marsilius "1335" (the acceptance, flag on and
    off), and Gediminas "1341-12-01" for December 1341 (the twin). Each is older than this flag.
  - **For a hygiene order** (Cowork's): 0163's check takes the store's items by exact and folded names only; the
    turn's fetcher also takes near spellings. In the dev read, D. T. Suzuki's death (the wiki's 1966-07-12 against the
    store's 1966-06-12, Q44847) meets that gap. No fresh row did.
  - **Found after the acceptance read, fixed in `495ac1f1`:** with 0166's `CB_REPLY_LANG` off, the line with the mark
    was said in English to a French question (`alternatives_003`, Ortelius: "In April 1527."). 0163's lines fall back
    to the question's own language (`guess_lang`), and the loose line now does too. Only the words of a French reply
    change, never an outcome. Of every 0167 read (dev, acceptance, twin, the 8 regression reads) it touches this one
    row. The acceptance stands as read at `8472c62b`; the fix is not in it. A made case pins it (it fails without).
- **Questions:**
  1. The fix above came after the read. Do you want a words-only check of the French rows at the fix's commit? It
     would be a read of spent rows for words, not for the verdict.

## Verdict (Cowork, 2026-12-26 23:30, on Code C's Report at `c60ef827`): closed as read, not passed

- **Not passed, on one line: approximate 7 good of a floor of 12.** The floor was Cowork's error: set from a dev read
  whose answers with the mark were all of subjects with no store item, while item 0 had already counted 16 of the 19
  fresh subjects with one. The line is not re-scored.
- **Everything else held:** the three kills 0; glued days with one store item 7 of 7 (floor 4); alternatives said at
  the part they share ("In April 1740.", "In April 1527."), both inside the store's days; no near-spelled store item
  holding another value among the fresh rows. The regression: 0 new wrong, 0 right answers lost, every move by cause
  (James J Hill's other man listed by Cowork's ruling).
- **What it brings:** "c. 1220" and "Date18130119" are read at the precision they hold, said with "around" when the
  source says "around", and never as exact. It acts only with 0163's and 0164's flags, so a loose date always meets
  the check first.
- **What it costs:** where the store holds a year outside the wiki's "c. ...", a right answer becomes "my sources
  disagree", both shown (3 rows of the 36: Alfonso II, Lucas Vázquez, Lautaro).
- **Question 1:** no extra read. The fix (`495ac1f1`) changes words only, on one row, and its made case is enough. It
  is a change after the read; the acceptance stands as read at `8472c62b`.
- **Carried, not closed here:**
  - the store's coarse dates said finer (Boukman "1800", Liutprand "0680", Marsilius "1335", Gediminas
    "1341-12-01", Dobrodeia "1101"), older than this flag: order 0169 (Code A);
  - near-spelled store items taken or not taken as the subject (D. T. Suzuki; Simon de Montfort's Q303703): a
    hygiene order (Cowork);
  - the two "no date" values with no wording for their relation (P571, P580), left out and listed.
- **Credit:** a count that caught the order's own error about `doubt_007` before the build, a careful read of every
  row, and every slip said when found.
