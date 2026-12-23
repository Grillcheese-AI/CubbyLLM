# 0148 — Other firms: the firm-files reader on files it was not built on
status: open (Cowork, 2026-12-23, within 0139's direction); takers: Code A (the reader), Cowork (the firms and the rounds)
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
