# 0149 — Several fit, never one; and a kind is a kind in both languages: two safety fixes in the firm-files reader
status: closed as read, not passed (Cowork, 2026-12-23): read 1 killed (17 wrong of 600), read 1b killed (1 wrong of 600); read 2 not run; the rule binder goes to no pilot; taker: Code A
written: 2026-12-23 by Cowork · follows: 0139, 0148 (closed as read), 0144's schema-planning bench · hypothesis: 0139's

## Why
On three real test firms the typed path never answered wrong: 0 of 197 value replies on the two firms nothing was
fitted to. The schema-planning bench then read it on 600 generated samples with twin tables and questions that
two rows fit, and it answered wrong 20 times (Code A, 2026-12-23, `49819e9`).
- **18 of the 20 are one of several values that fit:** two rows, or two attributes, certify for the question, and
  the reader spoke one.
- **One is a kind crossed between languages:** an English "Location" bound a French firm's email column.
- **One is borderline:** "montant dû" took a contractor's fee.

Cowork's firms had no twin tables and almost no question that two rows fit, so their rounds could not see this.
"It never answers wrong" was true of those rounds and not of the reader.

**What it brings:** a firm's folder is full of look-alikes: last year's price list beside this year's, two
branches' client lists. A reader that picks one silently is wrong in the way that costs most, because its answer
looks certain. After this, it shows both, or says it can't tell.

## Build (Code A)
On the VM's side, so it holds whatever proposes the binding.
1. **Several fit, never one.** After a binding certifies, the check enumerates every other binding of the same
   question that also certifies (another row of the thing, another table holding it, another attribute the words
   fit). If their values differ and nothing in the question separates them, the reply shows each value with its
   place, or refuses. A word of the question that only one candidate's table, file or row holds does separate them.
2. **A kind is a kind in both languages.** An ask-word matches a column only when the column's kind is the kind
   asked (a place, a person, a date, an amount, an email, a phone). Trace how "Location" reached an email column,
   and close it as a rule about kinds, not about that word.
   - **What separates them, as registered** (Code A 18:54, Cowork 18:56, before any build or read):
     - A separating word is a content word of the question held by exactly one candidate, in one of four places
       of its own: its file's path, its sheet's name, its header, or the other cells of its row. Case and accents
       are set aside.
     - It is not a framing word, not a kind word, and not a word every candidate holds.
     - It is a whole token, never part of one: "2025" separates `factures_2025_T2`, "202" doesn't. Numbers and
       codes (a year, a quarter, an id) are tokens like words.
     - **Nothing else separates:** not order, not which file came first, not the glossary, the concepts or the
       lexicon (they widen, they never choose), and not an other-language wording.
     - When the candidates left hold the same value, the reply says it once and names every place. When they
       differ, it shows each with its place, or refuses.
   - **Twins, as written before the build** (Cowork 19:34, Code A's wording; changed only with Cowork's yes):
     - **Two tables are twins** when they share a key column (the twin's first column holds the bound key, its
       kind the same as the bound table's), and either:
       - **look-alike names:** the tokens of their file names (folder and extension aside) and sheets are the
         same once years (4 digits), quarters (`t1`..`t4`, `q1`..`q4`), other numbers and a closed list of copy
         and version words are set aside (`copy copie old ancien new nouveau v version final draft brouillon
         backup bak archive`); or
       - **the same signature:** the same multiset of column kinds.
     - **A column's kind:** the kind most of its cells are typed (date, id, person, org, status, amount, number,
       text), with text made email or phone when all its values have that shape.
     - **In a twin that holds the key,** the candidate is its one column of the bound column's kind, when it has
       exactly one. It's then a candidate like any other: one value, said once with both places; different values,
       unseparated, all shown, or a refusal.
     - **A twin that holds the key with no single column of that kind:** refuse (`twin_unmatched`).
     - **Tables that aren't twins are left alone.**
     - **Changed after the measurement, on Cowork's yes (19:52):**
       - **A:** between candidates from different tables, paths, sheets and row cells separate; headers don't
         (the header word is what bound the attribute).
       - **B, recorded as fitted to dev's twins:** names also look alike when one's tokens are the other's plus
         exactly one; signatures also match when the kinds differ by at most one column. Read 1 can't judge B
         (the same generator makes its twins); read 2's firm gets hand-written twins from Cowork.
   - **The guard on widened binds, as written before it is measured** (Cowork 20:50, Code A's wording):
     - **A widened bind** is an answer whose header holds no word of the question (the `widened` mark every answer
       carries).
     - **It gives no value** when the bound row holds another column of the bound column's kind (not the key,
       not the thing's own name). The reply names the headers that could hold it and asks which; it is scored
       refused (`widened_ambiguous`).
     - **The same kind:** a column's kind as for the twins (most of its cells' typed kind; text is email or phone
       when all its values have that shape). For text columns, from the values alone:
       - `code`: every value holds a digit and no space;
       - `name`: every value is 2 to 4 words, each word starting with a capital (a joining word between them:
         `and`, `et`, `&`, `de`, `of`, `du`, `des`);
       - `label`: every value is 1 to 3 words, none starting with a capital;
       - `text`: anything else.
     - **The fallback, measured too:** no widening in the typed path (glossary and concepts off).
     - **Taken:** the guard, if it leaves none of the 17 on the spent test (a diagnostic, not a read) and dev
       stays at 0 wrong; otherwise the fallback.
3. **"One side" on a disagreement stays a counted row,** as ruled on round 10. No change here.

Tested on made-up tables. Nothing from Cedar Row or Paysages Laforêt is used: they stay held out.

## Acceptance (pre-registered)
- **Regression, development:** Brightwater's rounds 1 to 7, 0 wrong on each; N and M per round beside the last
  numbers.
- **Read 1, generated:** a fresh schema-planning test (a new seed over the same held-out families, its sha256
  recorded before the read), read once by the rule binder: **0 wrong as the bench scores it. Kill: one.** Reported
  beside: planned right, refused, "several fit" shown.
- **Read 2, a real firm:** a fresh round of Cowork's on a held-out firm, with 0139's kinds and a new one, **"several
  fit"** (the right reply shows every candidate, or refuses). Read once at the same commit: **0 wrong. Kill: one.**
  Coverage is reported, not lined (0139's lines are closed).
- **The typed path goes to no pilot, and its flag stays off in the served preset, until both reads are clean.**

## Constraints
- Rules written after a row was seen are counted (`binder.FITTED`), with what they were seen on.
- Rounds 8 to 10 are not re-read.
- Every value spoken names its place. "Certified" is never written as "correct."

## Out of scope
- Coverage (the trained planner, 0144's proposed shard).
- Pairing a document's fact with a table's row beyond today's rule ("one side").

## Report
**Code A, 2026-12-23. Frozen; read 1 next, read 2 waits for Cowork's twin files.**

- **Built** (commits `f3e4e88` .. the freeze; `cubbyllm/worlds/firm/`: `several.py`, `twins.py`, `certify.py`,
  `binder.py`, `concepts.py`, `column_concepts.txt`, `glossary_office.txt`; `typed.py` for the shapes):
  - **Fix 2, kinds by shape:** a concept attaches to a column only where all its values have the concept's shape
    (email, phone, date, number).
  - **Fix 1, several fit, never one:** every binding that certifies is enumerated on the VM's side, then the
    registered separation:
    - other columns of the bound row that fit every word the bound one fits, or that are of its kind and fit one
      of them;
    - each twin table holding the key (structure, as written, with A and B on Cowork's yes): its one column of
      the kind, or a refusal (`twin_unmatched`);
    - each other file holding the key: the binder's own binding on that file alone, or its columns of the bound
      column's concept;
    - one value is said once with every place; values that differ and aren't separated come back as `several`,
      or the reply refuses.
  - **Refusals added:**
    - `points_elsewhere`: a question word only another file of the key holds;
    - `names_another_column`: a whole header named, of a kind not asked, with the bound column reached by the
      kind alone.
  - **Reader rules from the dev read, each general:**
    - a quoted span is the attribute ("la valeur « stock »": "valeur" is the frame);
    - an ask-word listed under more than one concept widens to none, but isn't left over where another word
      bound the column;
    - an alias inside a longer capitalised name that no row holds is no mention;
    - an amount, a price, a rate, a fee or a cost names a column and must be fitted, never excused as the kind;
    - every answer names its header and whether it was widened to.
  - **Generator** (`validation/builders/schema_plan_0144.py`):
    - a no_attribute wording is never a header the key's tables hold (E-893);
    - a copy's file name is never used twice ("Is C-572 paid?": the second `clients_ancien.csv` overwrote the
      first, and the truth's table was lost);
    - rate and price fit each other.
    - dev `defc45c5e1b413b135995045df4417438a940962f3ef6c90314e1e8b67b93fbb`, test
      `c03fa83384b89dc08ec5474257b73f3e3470edb1e2e1376876594ef49dd8f729` (seeds 1 and 2; the earlier sets are kept
      aside).
- **The widenings, judged one by one** (Cowork 19:52: which table is wrong):

  | pair | wrong table | fix |
  |---|---|---|
  | rate / taux → an invoice's Amount, an order's Total or Montant | reader | the glossary's amount group apart; amount no kind word |
  | montant / amount → a contractor's Taux or Hourly rate | reader | the same |
  | prix → an invoice's Amount | reader | price no kind word, must be fitted |
  | amount → an item's Unit price | reader | amount no kind word, must be fitted |
  | rate / taux → an item's Price or Prix | **generator** | a rate is a price (Brightwater's rate card is "Rate (CAD)"); the generator now lets them fit |
  | nom → Business name, beside Company | reader | `org_name` concept (Company is the firm's name too): both shown |
  | chef → Responsable, beside Supérieur / Reports to | reader | "superieur" and "reports" are managers, "chef" their ask: both shown |
  | name → Business name (no_attribute) | generator, as Cowork said | covered by `org_name` in the reader; the generator's map counts both as name_org |

- **Measured once more** (from a clean worktree at the frozen commit; configuration (a)):
  - **Dev, all 4,000 development samples:** right 1,134 of 3,027; refused right 858 of 973; **0 wrong** (52 before
    0149, at `1536683` on the old dev); 23 shown as `several`, 95 disagree. Log:
    [`schema_plan_0144_binder_dev_0149_frozen_2026-12-23.json`](../../validation/logs/schema_plan_0144_binder_dev_0149_frozen_2026-12-23.json).
  - **Brightwater rounds 1 to 7: 0 wrong in each.**
    - N right 17/20, 31/42, 31/47, 27/46, 58/76, 64/84, 58/81.
    - M right 0/0, 26/36, 22/35, 18/36, 29/35, 27/36, 26/34.
    - Absent 60/60 each.
    - The same as before 0149, except round 3's N (31, one more).
    - Log: [`firm_0149_brightwater_regression_2026-12-23.json`](../../validation/logs/firm_0149_brightwater_regression_2026-12-23.json),
      `fx`.
- **Not verified here:**
  - B is fitted to dev's twins; read 1's twins come from the same generator, so only read 2 (Cowork's
    hand-written twins) judges it.
  - Dev was read many times while building: it's development, and its 0 says nothing held out.
- **Tests:** `tests/worlds/test_firm_several_0149.py`, `test_firm_twins_0149.py`, `test_firm_kinds_0149.py`,
  `tests/validation/test_several_0149.py`; firm and guard suites 302 passed, 1 skipped.
- **Read 1, registered before it is read** (Code A, 2026-12-23): frozen commit `90c1af97fb4f`; a fresh test split
  (families Q3 and Q6, the held-out trades and wordings), 600 samples, seed 3, sha256
  `9b0a336a23f5eebfe9710819a489d1ca0b4abc21a596bf503898215e58406423`; the binder row, configuration (a), read once;
  kill at one wrong.
- **Read 1, read once: killed. 17 wrong of 600** (14 one-of-fitting); right 196 of 426, refused right 148 of 174,
  5 several, 5 disagree. Log:
  [`schema_plan_0144_binder_read1_0149_2026-12-23.json`](../../validation/logs/schema_plan_0144_binder_read1_0149_2026-12-23.json).
  - **16 are two columns of one concept in one table**, under the held-out wordings (a second status column beside
    "Statut actuel" or "Current status", a second place beside "Municipality", a second supplier beside "Fourni
    par", two titles or two leads). The question's word fits one; the reader can't know the other is the same
    attribute, so it says one. This is the in-row form of "several fit", and the kind test can't see it when no
    word fits the second column.
  - **1** is an answerable question answered from the wrong column ("Date de début").
  - None is a twin across tables; the twin test (A and B) wasn't the cause. Read 2 still waits for Cowork's
    hand-written twins.
  - Nothing was tuned on this set; it stays read.
- **The last round (Cowork 20:50): the guard on widened binds, and the fallback, measured once each.**
  - Configuration (a). The spent test is a diagnostic, not a read: nothing from it went into a rule. Logs:
    `schema_plan_0144_binder_{dev,spent}_0149_{guard,nowiden,noanswer}_2026-12-23.json` and
    `firm_0149_brightwater_regression_2026-12-23.json`.
  - Right / wrong, by language pair (question on schema), en-en, en-fr, fr-en, fr-fr:

  | variant | dev right | dev wrong | spent right | spent wrong | Brightwater N right r1..r7 (0 wrong in all) |
  |---|---|---|---|---|---|
  | the guard (`CB_FIRM_WIDEN_GUARD=1`) | 606, 168, 72, 256 | 0 | 106, 15, 12, 63 | **1, 7, 1, 2** | 16, 29, 28, 25, 55, 62, 54 |
  | glossary and concepts off | 524, 115, 42, 256 | 0, 0, **3**, 0 | 108, 7, 8, 63 | 0, 0, **1, 3** | 8, 21, 21, 17, 41, 49, 36 |
  | no widened answer (`=all`) | 441, 27, 12, 256 | 0 | 106, 3, 6, 63 | 0 | 10, 26, 19, 17, 45, 54, 37 |

  - **The guard leaves 11 of the 17**, so by the rule widening goes off.
  - **Glossary and concepts off doesn't turn widening off:** its 7 wrongs are widened answers through the binder's
    built-in word matching ("nom" to "Business name").
  - **Taken: no widened answer (`CB_FIRM_WIDEN_GUARD=all`),** the Build's definition of a widened bind turned off:
    0 wrong on dev, the spent test and Brightwater.
  - **The cost:** cross-language answers nearly all go (dev en-fr 168 to 27, fr-en 72 to 12), and Brightwater's N
    right falls by 3 to 21 a round. Brightwater's M right with it: 0, 20, 20, 11, 26, 23, 21.
- **Frozen for read 1b:** `65f9a96`, configuration (a) with `CB_FIRM_WIDEN_GUARD=all`.
- **Read 1b, registered before it is read:** frozen `65f9a96`, configuration (a) with `CB_FIRM_WIDEN_GUARD=all`; a
  fresh test split, 600 samples, seed 4, sha256 `b2422dee6ca14296224d3d73103de526f0a9b7045fc5ee8782451c4b0c0fa460`;
  the binder row, read once; kill at one wrong. If killed, 0149 closes as read, not passed (Cowork 20:50).
- **Read 1b, read once at `65f9a96`: killed. 1 wrong of 600** (one of the two that fit); right 146 of 416, refused
  right 164 of 184, 15 disagree, 4 several. Log:
  [`schema_plan_0144_binder_read1b_0149_2026-12-23.json`](../../validation/logs/schema_plan_0144_binder_read1b_0149_2026-12-23.json).
  - **The cause is a gap in the build, not in the rule.** The no-widened-answer check ran on the bound cell, before
    the separation. A key held in a table and its look-alike (`inventory` and `inventory_2024`); the question's
    words separated the look-alike, and the reply came from its column, under a header holding no word of the
    question: a widened answer the rule, as written, refuses.
  - The check belongs on the cell the reply answers from. I haven't changed it: the read is spent.
- **0149 closes as read, not passed** (Cowork 20:50): the rule binder goes to no pilot; the guard (`CB_FIRM_WIDEN_GUARD`,
  off by default) stays in the host for the trained planner, with the gap above to close first.
- **Closed by Cowork, 2026-12-23, both logs checked.**
  - Read 1 (seed 3, `9b0a336a…`): 17 wrong of 600. Read 1b (seed 4, `b2422dee…`): 1 wrong of 600. Both killed.
  - **No answer made with the question's own word was wrong in either read:** 178 right and 0 wrong in read 1, 146
    right and 0 wrong in read 1b. All 18 wrongs are widened answers (17 and 1); 18 widened answers were right, all
    in read 1.
  - **Read 2 was not run.** Cowork's round 11 (Cedar Row with look-alike files, 40 `several` rows) stays unread,
    for the trained planner.
  - **What carries forward:** the host gives a value only from a column the question's own word names, checked on
    the cell the reply answers from; anything else is asked back. That guard stands in front of any proposer.
    Coverage is the trained planner's job (0144).
  - The typed path's flag stays off in the served preset.
