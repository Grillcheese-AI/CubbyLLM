# 0149 — Several fit, never one; and a kind is a kind in both languages: two safety fixes in the firm-files reader
status: open (Cowork, 2026-12-23, within 0139's direction); taker: Code A, before 0147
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
(empty)
