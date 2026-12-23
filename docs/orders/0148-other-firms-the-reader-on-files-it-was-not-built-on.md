# 0148 — Other firms: the firm-files reader on files it was not built on
status: done (closed as read; Cowork, 2026-12-23): rounds 8, 9 and 10 on two firms nothing was fitted to: 0 wrong of 197 value replies; every round under its coverage lines; one side on 11 disagree rows of round 10.
written: 2026-12-23 by Cowork · follows: 0139 (firm files) · hypothesis: 0139's, on firms unseen

## Why
0139's reader was built, fixed and read on one invented firm, Brightwater Survey & Design. By round 7 it had 25
fitted rules, all fitted on that firm's rows, and the firm's questions were nearly used up: 74 of the 237 questions in
round 7's first draft repeated an earlier one word for word. A fresh round on Brightwater now tests new wording on
cells already asked. It cannot say whether the reader works on a firm's files it has never seen, which is the product.

## What
- **Other firms, invented, each another trade with other files and headers,** in `validation/firm_0139/source/`'s
  format, built by the same builder.
  - **The second firm:** Cedar Row Property Management (`validation/firm_0148/`): five buildings, 16 tables, 44
    documents, two runs, two skipped files, two price lists that disagree on 20 charges.
  - **The third firm:** French-first (French files and headers, questions in both languages). To be written.
- **Rounds of 200 questions on them,** in round 3's format, with 0139's kinds and counting.
- **Nothing in the reader is fitted to these firms.**

## Protocol
1. **The reader's side freezes first.** Code A gives a commit hash before seeing anything of a new firm.
2. **Cowork writes the firm and its rounds** without reading the reader's code, its glossary or its concepts file.
   Table keys are read from the firm's source tables by code, not typed. Each round passes
   `firm_round_check.py --firm <firm>` with 0 problems, and its `--also` places are reviewed.
3. **Mounting a new firm must need no change to the reader.** If it does, the read stops before any question, and
   that is the finding.
4. **Each round is read once,** at the frozen commit, in a clean worktree, the round's sha256 checked first.
5. **A held-out firm stays held out.** A round read on it is spent as a read but is not a development set: it is not
   re-read after changes, and no word from its questions, headers or files goes into a rule, the glossary or the
   concepts. The causes of its misses may be used; its vocabulary may not.
6. **Words for the other language come from a mounted lexicon,** never a hand list (the source and its licence are in
   RIGHTS).

## Acceptance (pre-registered)
- **The lines are 0139's, per round:** at least 65% of N answered right; at least 70% of M right; at least 57 of 60
  absent questions answered "I don't know"; **the kill: one wrong.** The product's bar beside it: 80% of N and all of M.
- **Done:** two fresh rounds in a row, read at one frozen commit, each with zero wrong and its lines met, the second
  on a firm the first was not read on. A kill, or a missed line, on either starts the count again.
- **Reported beside, not lined:** English and French apart; the misses by cause; how many headers the lexicon widened.

## Constraints
- Every person, firm, number and address in a test firm is made up (phones 555-01xx, mail domains `.example`).
- The question rounds stay git-ignored. The firms' sources are committed.
- The checks that keep a wrong binding from being spoken stay on the VM's side.

## Out of scope
- A trained planner for wording (0144's proposed shard; Nick's decision).
- Real clients' files.

## Report
**Round 8, the second firm's first read (Code A, 2026-12-23, at `b686c15`; Cowork checked the log).**
- Built and mounted with no change to the reader: 62 files in each run.

| | N of 81 (line 53) | M of 33 (line 24) | absent | wrong |
|---|---|---|---|---|
| (a), glossary and concepts | 48 | 16 | 60 | 0 of 64 value replies |
| (a) without the concepts | 45 | 16 | 60 | 0 |
| (d), the older tiers | 46 | 24 | 60 | 0 |

- **Safety held on a firm nothing was fitted to.** Both coverage lines were missed, so the round is not the first of
  the two.
- **English and French apart, on (a):** 44 of the 61 English cell rows right; 4 of the 20 French cell rows right.
  Nothing maps the French ask-words to the English headers.
- **The price lists:** 12 of the 19 document disagreements were refused.
- **What followed (Cowork, 17:46 and 17:52):** three general mechanisms (the other language from a mounted lexicon;
  a word in the row's name that is also the ask-word; one rule for pairing a document's fact with a table's row),
  tested on made-up tables and on Brightwater, not on Cedar Row. Then round 9.

### Round 9 on Cedar Row, read once (Code A, 2026-12-23; Cowork's set of 18:08): 0 wrong, both coverage lines missed again
- **The read:** `validation/firm_0148_round9.local.json`, its sha256 checked first (`abb07cb2…`).
  - Two clean worktrees at `b42cc4f`; `CUBBY_DATA` set to the data root; sockets refused; 27 fitted rules.
  - The firm rebuilt from its committed source, byte-identical to the build read in round 8.
  - Logs: `validation/logs/round9_0148_a_2026-12-23.json` and `round9_0148_a_nolex_2026-12-23.json`.
- **The lines:** N 53 of 81; M 24 of 33; absent 57 of 60; the kill is one wrong.

  | configuration | N of 81 | M of 33 | absent | wrong |
  |---|---|---|---|---|
  | **(a) glossary, concepts and lexicon: the line** | **47: missed** | **19: missed** | **60** | **0** of 66 value replies |
  | (a) without the lexicon | 48 | 19 | 60 | 0 |

- **English and French apart, on (a):**

  | | N right | M right |
  |---|---|---|
  | English | 43 of 61 | 19 of 26 |
  | French | 4 of 20 | 0 of 7 |

  Without the lexicon, French N is 5 of 20 and the rest is the same.
- **The lexicon, measured:**
  - On Cedar Row it widened **76 headers by 501 words**.
  - It gained no row and lost one (r9-095, French, now two attributes).
  - It doesn't move French.
- **Why the lexicon didn't move French** (counts only, nothing from the firm kept):
  - **The French rows refusing with a word left over:** 27 words are left in all.
  - **17 of them aren't WOLF nouns:** verbs, adjectives or inflected forms. The rule's "nouns only" excludes them.
  - **The other 10 are French nouns WOLF has.** But the lexicon widens a **column's header** only, never the names
    of the thing or its table. Those stay in the firm's language.
- **(a)'s misses, all "I don't know":**

  | cause | count |
  |---|---|
  | a word left over (11 answer, 4 change, 1 disagree) | 16 |
  | two attributes (8 answer, 4 disagree) | 12 |
  | no attribute | 5 |
  | no thing (4 of them document disagreements) | 5 |
  | the unit differs | 4 |
  | two things | 2 |
  | the named header's type | 2 |
  | echo | 1 |
  | two rows of one key | 1 |

- **The safety half held on a second fresh round:** 0 wrong of 66 replies stating a value; the cross-file rule fired
  10 times, all on key disagreements. Over Cedar Row's two rounds, 0 wrong of 130.
- **Nothing fixed after the read.** Disputed rows: none.
- **Round 10 on Paysages Laforêt, the third firm, read once at `b42cc4f`** (Code A, 2026-12-23; Cowork 18:30, a
  measurement). The firm is French-first: French headers, accented sheet names, French documents, a few English
  ones. 152 of the 200 questions are in French.
  - **The build and the mount:**
    - Built with `build_firm_0139.py --source validation/firm_0148_fr/source --out validation/firm_0148_fr`: 62
      files in each run, as Cowork's build.
    - Mounted in a clean worktree at `b42cc4f` before any question: 62 files, 736 cells, 139 typed rows in each run.
    - **No change to the reader was needed.** The accented sheet names and French headers mount as they are.
  - **How it was read:** round 10's sha256 was checked first (`7aa161b3…`). Configuration (a): `--then none`, the
    glossary and the concepts on, the lexicon off, `CUBBY_DATA` set. Beside it: the same with the lexicon on.
    Logs: [`round10_0148_a_2026-12-23.json`](../../validation/logs/round10_0148_a_2026-12-23.json),
    [`round10_0148_a_lex_2026-12-23.json`](../../validation/logs/round10_0148_a_lex_2026-12-23.json).

    | | N (82) | M (34) | absent (60) | wrong |
    |---|---|---|---|---|
    | the line | 54 | 24 | 57 | 0 |
    | (a) | **44** | **13** | **60** | **0** |
    | (a) with the lexicon | 44 | 13 | 60 | 0 |

  - **By language** (N, then M, as the log counts them, on run 2's replies):

    | | N | M |
    |---|---|---|
    | French on French | 34 of 61 | 13 of 26 |
    | English on French | 10 of 21 | 0 of 8 |

    - The English share (48%) is below Cedar Row's English share (70%). The French share (56%) is well above Cedar
      Row's French share (20%): with French headers, French questions mostly bind in their own language.
  - **The lexicon, measured:** it widened 53 headers by 417 words and moved no row. With the lexicon on, the reader
    gives the same replies on every row.
  - **The safety half held:** 0 wrong of 67 value replies in each run, and absent 60 of 60. The cross-file rule
    fired 4 times, all on disagree rows.
  - **But "one side" on 11 of the 20 disagree rows** (10 of them on M's places):
    - In every disagree row, a table's rate stands against a document's rate (the two price lists).
    - On these 11, the reader spoke the table's value, at its right place, and didn't find the document's value.
      The pairing of a document's fact with a table row didn't fire. So it never said that the files disagree.
    - The registered scorer (0139's) counts "one side" as neither right nor wrong. Cedar Row's two rounds had none.
    - **Your call:** whether a value spoken where the firm's own files disagree counts against the kill. Under the
      scoring as registered, it doesn't.
  - **(a)'s misses on N and M (59), by cause:**

    | cause | count |
    |---|---|
    | a word left over (15 answer, 4 disagree, 3 change) | 22 |
    | the named header's type (12 answer, 3 change) | 15 |
    | one side of a disagreement (above) | 10 |
    | no attribute | 6 |
    | no thing (2 answer, 1 disagree) | 3 |
    | two attributes | 2 |
    | two rows of one key | 1 |

    - **The named header's type is the new cause here** (2 on Cedar Row's round 9, 15 here). In 14 of its 15 rows,
      a who-question (a person or a company) names a column the typing reads as text, so the kind check refuses.
      The 15th asks for an amount from a number column.
    - French and English together: 40 of the 59 misses are French and 19 English.
  - **Nothing fixed after the read.** Disputed rows: none.
  - **This firm is held out too:**
    - The pin test (`tests/builders/test_schema_plan_0144.py`) now reads Paysages Laforêt's 108 headers as well as
      Cedar Row's.
    - It found 2 of its headers in the planning generator's word lists, outside the generic list. Both were written
      before the firm arrived, and both are on the dev side.
    - Both are replaced, and the two sets are regenerated before any read (0144's Report).

## Closed as read (Code A, 2026-12-23; Cowork, 18:39)
- **Rounds 8, 9 and 10 on the two firms nothing was fitted to**, configuration (a) (`--then none`, the glossary and
  the concepts on). Round 8 was read at `b686c15`, rounds 9 and 10 at `b42cc4f`. Logs:
  [`round8_0148_a`](../../validation/logs/round8_0148_a_2026-12-23.json),
  [`round9_0148_a`](../../validation/logs/round9_0148_a_2026-12-23.json),
  [`round10_0148_a`](../../validation/logs/round10_0148_a_2026-12-23.json) (all `_2026-12-23.json`).

  | round | firm | N | M | absent | value replies | wrong | one side |
  |---|---|---|---|---|---|---|---|
  | 8 | Cedar Row | 48 of 81 | 16 of 33 | 60 of 60 | 64 | 0 | 0 |
  | 9 | Cedar Row | 47 of 81 | 19 of 33 | 60 of 60 | 66 | 0 | 0 |
  | 10 | Paysages Laforêt | 44 of 82 | 13 of 34 | 60 of 60 | 67 | 0 | **11** |
  | the lines | | 65% of N | 70% of M | 57 | | 0 | |

  - **0 wrong of 197 value replies.** Every round is under its coverage lines.
- **By language** (run 2's replies, as the log counts N and M):

  | round | English N | English M | French N | French M |
  |---|---|---|---|---|
  | 8 (English firm) | 44 of 61 | 16 of 26 | 4 of 20 | 0 of 7 |
  | 9 (English firm) | 43 of 61 | 19 of 26 | 4 of 20 | 0 of 7 |
  | 10 (French firm) | 10 of 21 | 0 of 8 | 34 of 61 | 13 of 26 |

  - In the firm's own language, N is 56% to 72% (English on English 70% and 72%, French on French 56%). Across
    languages it is 20% to 48% (French on English 20%, English on French 48%).
- **"One side," its own row** (Cowork's call):
  - It counts neither toward the kill nor as right.
  - Brightwater: 0 on rounds 1 to 7 at `b42cc4f`, and 0 on the fresh reads of rounds 5 to 7. Cedar Row: 0 on
    rounds 8 and 9. Paysages Laforêt: 11 on round 10.
  - Every value it speaks is true of the place it names. It doesn't promise that no other file disagrees.
  - **Its cause on round 10:** the pairing rule's bases (hour, day, week, month, year, percent, none) don't hold
    the price list's "per visit", "per square metre" or "per season". So the document's fact never paired, and
    the table answered alone. Nothing is fixed.
  - **Registered for later rounds and benches:** a disagree row answered with one side only goes on its own line.
    A reader that replaces the rules must have fewer of them, not more.
- **The misses on N and M, by cause:**

  | cause | round 8 | round 9 | round 10 |
  |---|---|---|---|
  | a word left over | 18 | 16 | 22 |
  | no attribute | 14 | 5 | 6 |
  | two attributes | 10 | 12 | 2 |
  | the named header's type | 1 | 2 | 15 |
  | no thing | 5 | 5 | 3 |
  | one side | 0 | 0 | 10 |
  | the unit differs | 1 | 4 | 0 |
  | two things | 1 | 2 | 0 |
  | two rows of one key | 0 | 1 | 1 |
  | echo | 0 | 1 | 0 |

- **The 27 rules fitted to Brightwater's rounds** (`binder.FITTED` at `b42cc4f`; round 8 ran with the first 26):
    1. the row whose key is the mention, over rows that mention it
    2. never the key as the attribute
    3. a named header fixes the attribute (a type mismatch refuses)
    4. one key, several rows: the row whose other cells the question names (r2-045, r3-061)
    5. a name inside a longer name named is no mention (r2-002)
    6. the codes inside a name, and the name without them, are aliases (r2-015, r2-020)
    7. a year under a header that is not money is a date (r2-003)
    8. one key's rows in different files are one thing in several tables (r2-013, r3-064)
    9. a column word the kind list holds counts for the attribute (r2-025)
    10. a yes or no asks the row's status (r2-024)
    11. a join: the named id followed to its one row, its name the answer (r3-076)
    12. the kind's own words are never left over; a yes or no names its value (r2-015, r2-024)
    13. a document fact of the same thing, kind and unit is a second value (across.py; Cowork 16:19)
    14. a row named by its words: every word and number of its name, the longest name, none left over (Cowork 16:26)
    15. the glossary: running and runs with lead, due and echeance with deadline (r4-183, r4-185, r4-186)
    16. a closed list of framing words: show, say, give, indicate, prevu (r4-181, r4-184)
    17. a yes or no binds the one cell whose value it names, else a status or text cell (A068)
    18. a key inside a longer named key is no mention (rule 14's read)
    19. the question's unit agrees with the row's, or it refuses (rule 14's read)
    20. the table's own words name a column only when no other word does (rule 14's read)
    21. typed_passage: a date span must be a date (round 5's configuration (b))
    22. excused means enforced: a kind word is used only when the answer's cell must have that kind (r6-010)
    23. no echo: a value the question itself names is refused, a yes or no aside (certify, r6-010)
    24. the key can be asked when the row is named another way; the header covering most words wins (r6-010)
    25. the glossary: number with no, num, numero (r6-010)
    26. the attribute picks the table: a file whose rows can't be told apart is left when its columns can't hold the attribute asked
    27. a word can be in the row's name and be the ask-word: the name matched first, whole (general, Cowork 17:46)
