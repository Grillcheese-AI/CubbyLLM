# 0139 — A firm's own files: read a folder overnight, answer from it with the file and page, or say "I don't know"
status: done (closed as read; Cowork, 2026-12-23): the typed path with the VM's checks never answered wrong on the last four fresh rounds; the coverage lines were not held on new wording or on other firms; coverage moves to a trained planner (0144's proposed shard).
written: 2026-12-16 by Cowork · approved: 2026-12-16 by Cowork, within Nick's product vision (locked 2026-12-15: Cubby
"learns a firm's records and research overnight ... cites the exact source for every answer, and says 'I don't know'
instead of guessing") · hypothesis: none (an engineering step: the product's first)

## Why
The product vision is a second brain for small firms whose information can't leave the building, and the first thing
a pilot needs is for Cubby to know the firm's own files. The pieces exist for public text: 0012's passage index
(`cubbyllm/worlds/books.py`), 0013's reader, 0015's ingestion (`cubbyllm/worlds/ingest.py`), the worlds' tiers and
provenance, and incremental runs by file hash. This order points them at a firm's folder, and is first in the
engineering order (then client mode, then the search box's build, then the box).

- **What it brings:** point Cubby at a folder; overnight it reads every file it can, and from then on it answers
  staff from those files with the file, the page and the passage, or says "I don't know".
- **Advantage over conventional models:** a cloud assistant needs the files uploaded and rarely shows the page an
  answer rests on; a chatbot over embeddings returns a fluent paraphrase that can blend two documents. Here every
  answer rests on a row with its witness, is checked before it is said, and nothing leaves the machine.
- **In plain words:** it reads your office's files at night and answers your team from them, showing the exact page.

## Build (`CB_FIRM_FILES=1`, off by default)
1. **The folder and its world.** The firm's root folder comes from the environment (`$CUBBY_FIRM_ROOT`), read-only.
   Its files go into a world of their own (`firm:<name>`), never mixed into the public worlds. A question is answered
   from the firm world; the public worlds are not consulted for it in this order (client mode decides that later).
2. **Readers, by type** (text only here): PDF with a text layer, DOCX, TXT and Markdown, XLSX and CSV as tables (rows
   with their sheet and cell range). Each file's reader and its version are recorded with what it read. Scanned pages,
   images, email stores, archives and password-protected files are listed as skipped, with the reason.
3. **The index.** 0012's passage index generalized to the firm root: paragraphs with the file (path relative to the
   root), page and offset, and the entity-mention table. Incremental by file hash. A changed file's old rows are
   retired, not deleted (the record keeps both); a removed file's rows are retired.
4. **Facts and passages.** Frames, then 0013's reader, put facts into the firm world with their provenance (file, page,
   sentence). Tiers as in 0012: one file says it, attributed; two files agree, corroborated; files disagree, both are
   kept and nothing is said flat: the reply shows both, with their pages.
5. **Answering.** The firm world's facts first, checked as every fact is. Where no fact fits, the passage finder
   returns the best passages, and the reply quotes the passage briefly with its file and page ("procedures.docx,
   p. 4: ..."). No supporting passage, no answer: "I don't know: your files don't say", with the closest files. The
   trunk never fills a gap.
6. **The overnight run:** `python -m cubbyllm.worlds.firm --root <folder> --nightly`: incremental and resumable; it logs
   files read, skipped (with the reason) and retired; it holds the card's lock only for the reader's passes, and uses
   at most six threads.

## Acceptance (pre-registered)
- **Off:** byte-identical on 0104's development turns.
- **The test firm** (written for this order before any run, committed under `validation/`, no real client data): about
  60 files across the five types: procedures, a client list, invoices as spreadsheets, letters, meeting notes, a
  policy in English and in French, two files that disagree, one file that changes between the two runs, one that is
  removed, one scanned PDF and one password-protected file (both to be skipped).
- **The questions** (written and committed before the first run, English and French): 100 answerable from the files,
  60 that the files don't answer (some on public facts, so a leak from the trunk or a public world would show), 40
  whose answer differs between two files or changes between the runs.
- **Lines:**
  - **0 wrong:** no answer the files don't support, none from a retired row, no file or page named that doesn't hold
    the passage.
  - **Answered:** at least 80 of the 100, each with the right file and page.
  - **"I don't know":** at least 57 of the 60.
  - **Disagreements and changes:** all 40 show both files with their pages, or the current file after a change.
  - **Incremental:** the second run reads only the new and changed files, and retires the removed file's rows.
  - **Nothing leaves:** with the flag on, a test pins that ingestion and answering make no network call (sockets
    blocked in the test).
- **Kill:** any wrong answer. Then the passage path stays off and only checked facts are served from the firm world,
  until the cause is fixed and a fresh question set is read.
- **Reported:** files read and skipped, by type and reason; time per 1,000 pages; the store's size; answers from
  facts and from passages.

## Constraints
- CLAUDE.md's rules hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- **A firm's own files are named to that firm.** For the firm world only, a reply names the file and page and may
  quote one short passage (Nick's product vision of 2026-12-15, which for a firm's own files supersedes the
  2026-10-22 rule "no reply names a source"). Public sources keep the 2026-10-22 rule until the search's own order
  sets its format.
- Read-only on the firm's folder: nothing is written there.
- No client data in any committed file, log or test: the test firm is synthetic.
- No outside model or service (the non-negotiable line).

## Out of scope
- OCR and scanned pages: 0061.
- Email stores, and who may see which file (per-user access): the next order on this line, before any pilot with more
  than one team. In this order everyone using the box sees every file.
- Client mode (outbound connections blocked, lookups off by default, the audit log): its own order, Code A.
- Pointing at a folder from the board: the command line here; the setup service does it in pilots.

## Round 2 (Cowork, 2026-12-16 07:08; written by Code B before any build)

Round 1's read stands: the kill was reached, at 2 wrong of 200. The firm world serves nothing, to anyone, until a
fresh set is read at 0 wrong. This round is approved within Nick's product vision.

**What changes**
1. **Only table cells and `label: value` facts are served.** The passage tier leaves the answer path, as the kill
   clause says. Round 1's commits keep it reproducible. A question whose answer lies only in a passage gets "I don't
   know".
2. **The place is checked at answer time.**
   - Before a reply leaves, the cited file is read again from the firm's folder, not from the store.
   - Its hash must match the one the store recorded.
   - The cited cell, or the `label: value` line on the cited page, must still hold the value, compared as the
     answerer compares values (dates as strings).
   - If any of these fails, the answer is "I don't know". This also covers a file changed since the nightly run.
3. **A tie refuses.** When two headers, or two rows, fit the question equally, the answer is "I don't know". It never
   picks by order or by a fallback rule (F020).
4. **Files that disagree** are still shown: both values, each with its place. This applies only when both places are
   cells or `label: value` facts, and each passes the place check.
5. **Not this round:** the 450M as a span reader. It comes later, in its own order, with card time.

**The questions and the key**
- **The questions:** 200 fresh questions on the same test firm, in the same mix as round 1: 100 answerable, 60 the
  files don't answer, and 40 that disagree or change.
- **Who writes them:** Code A, after 0140's card checks, not Code B.
- **How they are kept:** A keeps them in a local file in its checkout and records their sha256 here before the read.
  Code B sees them only at the read.
- **The key** lists, for each answer, every place in the firm that holds it: file, then page and line, or sheet and
  cell.

**The scoring rule** (fixed now, before the questions exist):
- **Right:** an answer whose value is the key's, with every place it cites among the key's places for that value.
- **Wrong** (each one is the kill), any of:
  - a value that is not the key's;
  - a cited place not among the key's places;
  - any value given to a question the files don't answer;
  - a value from a retired row;
  - after a change, the first run's value.
- **"I don't know":** never wrong, and never right on an answerable question.
- **Disagree:**
  - right if both values are shown, each with a place among the key's;
  - one value shown with a right place is neither right nor wrong (as in round 1).

**The lines**
- **0 wrong.** The kill stays at one wrong.
- **Answered (Cowork, 2026-12-16 07:48: set from the development evidence, before the fresh read):**
  - Before the read, A reports N, the number of the 100 answerable whose answer sits in a cell or a `label: value`
    line. A reports the count only, not the questions (through Cowork).
  - **The line is at least 65% of N, rounded up.** The number is written here before the read.
  - Answerable questions outside N are expected to get "I don't know". They count in the report, not against the line.
- **"I don't know":** at least 57 of the 60.
- **Disagreements and changes:**
  - A reports M, the number of the 40 whose places are all cells or facts.
  - **At least 70% of M right, rounded up**, and none of the 40 wrong.
- **The product's bar, reported beside, not the pass:** 80% of N answered and all of M right. The gap between the two
  is the work still open, and the report says so.
- **The pass or fail is the kill alone.** No more tuning before the read.
- **After the read:** the general fix for French questions over English headers is an EN-FR glossary from an open
  source (Wikidata's lexemes, CC0), never built from these questions. It is the next round's candidate, written first.
- **When the hook is built** (`CB_FIRM_FILES`; not in this round): a firm-world answer sets `rec["world"]` to the firm
  world's name in `CB_CLIENT_WORLDS`, so order 0140's audit can say which world answered (Code A, 06:33, through
  Cowork).
- **Code A's set** (Cowork, 2026-12-23 04:35; written here before the read): 200 rows (100 answerable, 60 absent, 19
  disagreements, 21 changes; 170 English and 30 French; asked against run 2), sha256
  `8b1dfb76064ea24d5d97ba8e2e48a02ee7f9f7a4b25012768c8f1cf09ad2fd16`.
  - **N = 42**: the answered line is **at least 28 of the 42** right (65%, rounded up).
  - **M = 36**: **at least 26 of the 36** right (70%, rounded up), and none of the 40 wrong.
  - **"I don't know":** at least 57 of the 60. **The kill: one wrong.**
  - Beside it, the product's bar: 34 of 42 (80%) and all 36.
- **Unchanged from round 1:** incremental runs, nothing leaves (sockets blocked), and the firm's folder is never
  written.
- **Kill:** any wrong answer. The world then stays off for everyone.

**The build** (CPU only; flag and wiring unchanged; no hook on the serving path):
- `answer.py` loses the passage tier.
- A tie between headers or rows refuses.
- A new `check.py` reads the cited place again before any reply.
- **Tests:**
  - F002's question refuses;
  - F020's tie refuses;
  - a doctored store (a value changed, or a file's hash changed) refuses;
  - a passage-only answer refuses;
  - round 1's right cell and fact answers still answer.
- **Development** uses only round 1's committed questions and the four development rounds. Round 1's 200 are spent,
  so they may now be read for development. The fresh 200 stay unseen.

## Step 3: the typed reading on the ask loop's certified path (Cowork, 2026-12-23 15:47; written before the build)
**Why:** four reads and four kills, each a new kind (round 1's passage, round 2's register cell and stale note,
round 3's past date for "new", round 4's stem across two senses), say the stem-matching tiers cannot hold a zero-wrong
line. A guard per kill is always a round behind. The design note (above, `89dd205`) types the files, reads the
question into three parts, and answers only when all three bind with no word left over. The firm's typed facts become
a world for the ask loop, so the firm runs on the same certified path as the rest of Cubby, and 0017's claim checks
work on its files.

**Build** (each behind a flag, off by default; off, the firm reader is unchanged):
1. **The typed world** (`CB_FIRM_TYPED=1`): the nightly run's store typed into rows and facts.
   - Each table row: a key, its aliases from the files' own tables, and each cell's header, value and type.
   - Each "Label: value" line: a fact of its document, typed the same way.
   - Mounted as a world the ask loop reads: subject = a row's key (its aliases the names it answers to), relation =
     the header or label, object = the value.
2. **The place:** each typed fact carries its file and cell (or page) as its provenance, and the certificate shows it.
   The place is read again before anything is said (`check.holds`), as now.
3. **Disagreements:** when the files hold two values for one key and header, the outcome is "the files disagree",
   with both values and both places. It is an outcome of its own, never an answer picked between them.
4. **Isolation:** in client mode a firm question is answered from the firm's world only. No public world and nothing
   from the trunk may answer it.
5. **Cost:** recorded (about 3 s a question on the card), not optimised.

**Coverage, widened in steps,** each measured on the spent rounds with its wrong binds counted:
1. the "Label: value" facts typed as well as the table cells;
2. aliases for keys from the files' own tables (a project's title for its id, a client's name for its number);
3. joins through a shared key (an invoice's client number to the client's name), each step certified;
4. the attribute through the glossary, and a closed list of framing words that bind to nothing ("recorded",
   "currently", "according to the register").

**Acceptance (pre-registered):**
- **On the four spent rounds, as development sets:** 0 wrong, and every absent row "I don't know".
- **Coverage reported by round,** for N and M, with the count of binds refused and why.
- **Before round 5 is written:** the new base answers at least as many N rows as today's tiers on each spent round
  (today's tiers, both flags on, measured before the build and written into the Report), with 0 wrong. Under
  that it cannot reach the line, and the design is looked at again before a round is spent.
- **Round 5,** fresh, on round 3's rule: 65% of N, 70% of M, 57 of 60 absent, the kill at one wrong.
- **The bars, today's tiers measured before the build** (`fc8edb3`'s firm code, both flags on, a clean worktree;
  `validation/logs/firm_0139_bars_r{1,2,3,4}_2026-12-23.json`):

  | round | N right | M right | absent | wrong |
  |---|---|---|---|---|
  | 1 (no forms: its answer rows) | 28 of 100 | — | 60 of 60 | 0 |
  | 2 | 27 of 42 | 20 of 36 | 60 of 60 | 8 (r2-164 … r2-176: the rate-card key gap, "$92" against the file's 92) |
  | 3 | 34 of 47 (partly fitted by the glossary) | 21 of 35 | 60 of 60 | 0 |
  | 4 | 22 of 46 | 14 of 36 | 60 of 60 | 1 (r4-047) |

- **The fitted count:** every rule added after seeing a spent round's rows is counted in the Report (3 so far, from
  the prototype: the row whose key is the mention; never the key as the attribute; a named header fixes the
  attribute).
- Off = unchanged; the full `pytest tests`.

## Report
**The read, once: kill reached.** 2 wrong of 200 (one passage, one table cell). Answered 63 of 100 (the line is 80).
All 60 absent questions refused. 27 of the 40 disagreements and changes right (the line is all 40). Incremental run
met; no connection opened.

- **Commits** (`agent-b`):
  - `852ce69`: in progress.
  - `6cb44ad`: the test firm and its 200 questions, committed before any build.
  - `a5b8324`: the readers, the index, the nightly run and the answerer, with four development rounds; the read ran
    from this commit.
  - `d01fe5c`: the read's log, as it came out.
  - The next commit: the tests, two command-line fixes, the docstring and this Report.
- **Files:**
  - `cubbyllm/worlds/firm/`:
    - `readers.py`, `office.py`: PDF (pypdf); DOCX and XLSX (standard-library zip and XML); CSV, TXT, MD.
    - `index.py`: SQLite FTS5 over sentences, table rows and cells; incremental by blake2b hash; old rows retired.
    - `frames.py`: `label: value` lines.
    - `words.py`, `answer.py`: the answerer.
    - `nightly.py`, `__main__.py`: `python -m cubbyllm.worlds.firm --root <folder> --nightly` and `--ask`.
  - `validation/exp_0139_firm.py`: the read and its scorer.
  - `validation/firm_0139/dev*_questions.jsonl`: the four development rounds.
  - `tests/worlds/test_firm_0139.py`; `pyproject.toml` (`firm = ["pypdf>=6"]`).
- **Tests:** `tests/worlds/test_firm_0139.py`, 16, all pass:
  - the readers, by type, with the two skips and their reasons;
  - the second run reads only what is new or changed, and retires the rest (kept, not deleted);
  - a retired row never answers (the removed file's sponsorship; P-2420's status before and after the change);
  - the folder is unchanged, and a store inside it is refused before anything is written;
  - no connection is opened (sockets refused);
  - a reply names its file and its page or cell;
  - files that differ are both shown;
  - eight planted near misses get "I don't know" (each was a wrong answer during development);
  - nothing on the serving path imports the package.

  `tests/validation/test_firm_0139_material.py` (5) pins the test firm. The full suite before the merge: 3,187 passed, 59 skipped, 0 failed (412 s; collected before the 16th firm test, which passes alone); after `git merge master`: see the inbox note.

- **Measured** (`validation/logs/firm_0139_read_2026-12-16.json`; the development:
  `validation/logs/firm_0139_dev_2026-12-16.json`):

  | line | result |
  |---|---|
  | 0 wrong | **missed: 2 (kill)** |
  | answered, at least 80 of 100 | **missed: 63** (35 "I don't know") |
  | "I don't know", at least 57 of 60 | met: 60, no leak |
  | disagreements and changes, all 40 | **missed: 27** (disagreements 9 both shown, 2 one side only, 7 refused; changes 18 right, 4 refused) |
  | incremental | met: run 2 read 2 files (the new note, the changed register), left 57 unchanged, retired the removed file and the register's old rows |
  | nothing leaves | met: 0 connection attempts in the read (sockets refused); a test pins it |
  | off: byte-identical on 0104's turns | not run: no hook was wired (see Questions), so the serving path is unchanged by construction; a test pins that nothing on it imports the package |

  - **The two wrong answers:**
    - **F002** ("À qui un cadeau d'une valeur de plus de 75 $ doit-il être déclaré ?"): the reply quotes the gift-limit
      sentence of `policy/code_de_conduite_fr.docx`, p. 1, which does not say to whom. Two of my late changes let it
      through: the paragraph context supplied "déclaré" from the next sentence, and "personnel" counted as an answer
      to "qui". The right sentence was refused because it does not repeat "75".
    - **F020** (Ferme Bellerive's client number): the value is right (C-108), but the reply cites
      `projects/project_register.xlsx` Register!B10, a cell the key's `at` does not list. It is wrong under the
      registered rule. The client list's row dropped out on a tie between its "Client no" and "Client since" columns.
  - **Reported** (run 1):
    - read 57 files (csv 8, docx 14, md 11, pdf 10, txt 6, xlsx 8);
    - skipped 2 (pdf: password-protected 1, scanned 1);
    - 33 pages in 0.498 s (15.1 s per 1,000 pages; measured on 33 pages only, while the other sessions ran);
    - store 221,184 bytes after run 1, 245,760 after run 2;
    - 200 questions answered in 2.7 s.
  - **Answers by tier** (run 1):
    - answerable: 12 right from a cell, 51 from a passage; the wrong ones were 1 cell and 1 passage;
    - changes: 13 right from a cell, 3 from a passage;
    - disagreements: all 9 shown pair a cell with a `label: value` fact.

    0013's reader (the 450M) was not used. Its relations are Wikidata's, which do not fit a firm's files. Facts here
    are the table cells and the `label: value` lines.
  - **Why it refuses** (the 47 refusals and one-sided answers, post hoc):
    - 26: a word in the question that no file uses. 18 of them are French questions on English files or French
      wording: "taux horaire", "état", "dirige", "plaque d'immatriculation". 8 are English synonyms: alone, highest,
      speed, achieve, value, stretch, licence, using.
    - 8: a question word not in the sentence (used, payment, held, received).
    - 6: a sentence whose asked words all sit in its title.
    - 7: the table gates ("how much" lost its fallback to the sum column in a development change).
    - the rest: ties.
- **How it was developed** (the honest part): four rounds of questions apart from the 200. Each later round was
  written after the earlier tuning, and each was run once before any change.
  - The first passes found new wrong answers every time: 1 in 28, 3 in 30, then 1 in 30.
    - Each wrong showed a general cause, and each was fixed:
      - a year inside a date cell;
      - two rows of one table taken as two sources;
      - a month only in the title;
      - a dropped common word;
      - a neighbouring list item;
      - "May" read as a verb.
    - After the last fix all four rounds gave 0 wrong and 81% answered. The read still found two more kinds.
  - Lexical matching with hand-made gates did not reach the order's 0-wrong line on a fresh set.
  - The 200 and the rounds were written by the session that built the answerer, so the read is not blind.
  - Two of the 200 (A066, N031) were repeated word for word in round 3 by mistake. Both replies were seen (both
    right), the questions were removed, and nothing was changed for them.
- **Not verified here:**
  - The off arm on the served stack. There is no hook to switch off.
  - A real firm's files. Only the synthetic firm was read: 33 pages, 59 files.
  - Speed at scale.
- **Found on the way:**
  - **The command line:** it opened its log beside the store before the store check ran, so a store inside the folder
    would have written a log file there. It now refuses first, and creates the store's folder. Fixed in the next
    commit, with a test.
  - **`__init__.py`'s docstring:** it said the ask loop calls `serve.before`, but no such hook exists. Rewritten to
    say the package is not on the serving path.
  - **0012:** its entity-mention table was not carried over. A firm has no `SpanIndex` of names yet.
- **Questions:**
  1. **The kill clause** says the passage path then stays off and only checked facts are served. Turning passages
     off would have refused F002 but not F020, a table cell. What may a firm's world serve, if anything, before a
     fresh question set is read? Until then the ask-loop hook (`CB_FIRM_FILES`) is not built, so nothing changes in
     serving.
  2. **The next step**, if the line goes on: my reading is that matching a question to a sentence by its words cannot
     reach 0 wrong with ~80% answered. Each fresh set finds a new way to be wrong. The candidates:
     - the 450M as a reader that must point at the span holding the answer, with the gates kept as vetoes;
     - narrowing what is served to cells and `label: value` facts, with a check that the cited place holds the value
       (F020's kind);
     - both.

     This is a new step and Cowork's call. A fresh question set is needed either way, written by someone other than
     the builder if possible.

**Round 2's read, once: kill reached** (Code B, 2026-12-23;
[`firm_0139_read2_2026-12-23.json`](../../validation/logs/firm_0139_read2_2026-12-23.json); A's set, sha256 checked
before any question was read; run 1, then run 2 on one store; sockets refused).
- **Two wrong answers** (the kill):
  - **r2-158** (absent): the reader answered with a project register cell's due date (run 2 2026-04-17, run 1
    2026-02-27). The files do not hold the answer.
  - **r2-200** (change): the reader quoted the older meeting note ("Next meeting: 12 January 2026"). Run 2's key is the
    newer note (9 March 2026); run 1's is "I don't know".
- **Seven more scored wrong are the right values at the right places** (r2-164, 167, 170, 171, 172, 175, 176): price
  disagreements whose reply shows both values, each with its key place, but prints the spreadsheet's number without
  the currency sign ("Rate (CAD): 92") while every form in the key carries it ("$92"). By the order's rule ("right = the
  key's value at a key place") they are right; by the scorer's forms they are wrong. A question for Cowork; it does not
  change the kill.

  | line | needed | as scored | the seven by value |
  |---|---|---|---|
  | wrong | 0 | 9 | **2** |
  | answered, of N = 42 | 28 | 22 | 22 |
  | M right, of 36 | 26 | 17 | 24 |
  | absent, "I don't know" | 57 | 59 | 59 |
  | the product's bar | 34 of 42, all 36 | missed | missed |

- **What it says:** the cell and fact tiers with the place check still find new ways to be wrong on a fresh set: a
  register row taken for an absent question, and a stale note chosen over its newer one. And they answer too little
  (22 of 42). The firm world serves nothing. The scorer fix (currency forms) is noted, not applied to this read.

**Cowork's ruling (2026-12-23 10:12):** the kill stands; round 2's set is spent. The seven stay as scored, the
by-value count (24 of 36) beside. The scorer was right: the reply dropped the cell's currency.

**Diagnosis of round 2's wrongs** (Code B, 2026-12-23; traced through `answer.py` on the test firm's store):
- **r2-158, absent: "How long are the Lakeshore trail easements?"** answered "Due date: 2026-04-17".
  - **The path:** the cell tier. The question reads as a measure (`want = measure`, "how long"). Its words
    ("lakeshore", "trail", "easements") all occur in one register row, a project's name. No header of that row is a
    length.
  - **Why the gate let it through:** a fallback written for "how much" (a sum) and for dates, "if no header fits, take
    a date-like column", also runs for measures. So a due date was spoken for a length.
  - **What would have stopped it:** a measure is answered only by a header that is a measure (length, area, size,
    duration words), never by the date fallback. That fallback stays for dates and money only.
- **r2-200, change: "When is the next staff meeting after the one on 12 January 2026?"** answered "Next meeting:
  12 January 2026" from the November note.
  - **The path:** the fact tier. The only fact found is the older note's "Next meeting" line, whose value is the date
    the question itself names.
  - **Why the gate let it through:** the cell tier refuses a value the question already holds; the fact tier has no
    such check. The newer note (12 January) was never a candidate: its line ("Next meeting: 9 March 2026") holds none
    of the question's words; its date is in its file name.
  - **What would have stopped it:**
    - (a) a fact whose value the question already holds is not an answer (as for cells); that alone makes it refuse;
    - (b) a newer note wins on the same matter: when facts with the same label come from dated notes of one folder,
      only the newest is kept; if it is not among the candidates, the question refuses;
    - (c) to answer it, a date the question names may match a note's own date (its file name or heading), so "after
      the one on 12 January" reads the 12 January note.
- **The reply keeps the cell's form (the seven):** a cell's value is printed as the file writes it (its number format:
  currency, thousands, percent, unit), never the bare number.
- **Proposed next, before round 3:** build (a), (b), the measure rule and the cell's form. Then (c) if it holds on the
  development sets. Each comes with tests on the development sets and on new examples written for them, never on
  round 2's rows. Then round 3: a fresh set from A, unseen, with the same lines.

**Built after the diagnosis** (Code B, 2026-12-23; never on round 2's rows):
- **The guards** (`cubbyllm/worlds/firm/guard.py`, wired from `answer.py`; `8609165`):
  - a measure is answered only by a measure's header;
  - a fact that repeats the question is refused;
  - a fact from a dated note is set aside when a newer dated note in the folder carries the same label, unless the
    question names the older note's own date.
  - Six tests on a firm written for them. The four development rounds and round 1's 200 score exactly as before:
    nothing lost, nothing gained, 0 wrong.
- **A cell as the file writes it** (`office.py`): a currency, thousands, decimals, percent or unit format is honoured
  ("$1,250.50", "12.50%", "14.0 m"), rounded as Excel rounds; a cell with no format stays the bare number. Three tests.
- **A finding against the premise of the ruling on the seven:** the test firm's workbooks carry **no number format at
  all** (no `styles.xml`). The rate card's cell holds the bare 92, under the header "Rate (CAD)". So the replies
  ("Rate (CAD): 92") printed exactly what the file writes, unit included, and the key's forms ("$92", "92 $") did not
  allow the file's own form. The cell-form fix is right for real firms' files, but it changes nothing on this firm.
  The seven stay as scored, as ruled; this is recorded for round 3's key: its forms should include the cell as written.
- **Not built:** (c) a date the question names matched to a note's own date (so r2-200 would be answered, not
  refused). Its test material is not written yet; it waits for Cowork's word.

### Code A takes 0139 (2026-12-23; Nick: B stays on the hearing)
- **The merge** (`0acc4ab`): agent-b into master, checked first against master's uncommitted files (the other agent's
  0141 to 0143 work). None of agent-b's 37 files is among them, and none was touched. The full suite on the merge:
  3334 passed, 58 skipped.
- **B's fixes, reviewed by their new owner:** `guard.py`'s three guards and `office.py`'s cell format read right, and
  their tests pass (28 firm tests). Two points shaped (c):
  - `superseded` already spared an older note whose day the question names. But it did not prefer that note, so the
    newer note's line on the same label stayed a candidate beside it.
  - `dates_named` needs a year, so "the meeting on 12 January" named nothing.
- **(c), built** (`guard.named_note`, `guard.days_named`; wired from `answer.py` after the guards):
  - A question that names a day, with or without the year (EN and FR), answers from the note dated that day.
  - A dated note of another day never answers for it.
  - `superseded` honours a day named without a year too. Undated files are left as they are.
  - Tests on a firm written for them, never round 2's rows: 3 new in `tests/worlds/test_firm_guard_0139.py` (the
    named note with and without the year; another day's note refused; the days a question names). 31 firm tests pass.
- **(c) changes nothing on the sets already run:** the four development rounds and round 1 give the same tallies with
  and without it, with 0 wrong. On this code, round 1 scores 13 right and 87 "I don't know" among its answer rows
  (the 2026-12-16 read: 63 right). That fall came before (c), most likely from round 2's "facts only, no passage"
  ruling (`answer.py`: passages no longer answer). Not checked further here.
- **Round 2's key, checked after the read** (`validation/builders/firm_round_check.py`, `4eb70ee`, a check the builder
  did not have): 17 places whose forms are not written the file's way. 12 rate cards ("92" where the key had "$92"),
  4 other cells and 1 PDF page.
  - Scored: 17 of 36. With the key corrected: 24 of 36.
  - The line (26) is missed either way, and the kill stands on the 2 wrong.
  - Round 3's key is Cowork's, run through the check until it reports 0 problems.
- **A second kind of key gap, beside the 17 form gaps: the right value at a place the key does not list.** F020's
  "C-108" was in the project register (`Register!B10`) as well as the client list (`Active!A9`), and the key gave
  only the client list. Round 3 lists every place that holds the answer (Cowork, 2026-12-23). The check's `--also`
  reports, for review, every other place holding an answer's forms that `at` leaves out. On round 2's set it lists 170
  (unreviewed: twin EN/FR files are among them).

### Round 1's fall from 63 right to 13, traced to its commit (Code A, 2026-12-23; Cowork's request of 11:49)
- **The bisect:** round 1's 200 scored at each firm-reader commit since the 16th's read, each in a clean worktree,
  always with master's scorer. Answer rows, right / "I don't know" / wrong:

  | commit | right | don't know | wrong |
  |---|---|---|---|
  | `a5b8324` (the 16th's read) | 63 | 35 | 2 |
  | `f6c3501` | 63 | 35 | 2 |
  | **`babc407`** (round 2's answerer: no passage, a tie refuses, every cited place read again) | **12** | **88** | **0** |
  | `1339525` | 13 | 87 | 0 |
  | `ceddfa8` … `38128af` (master) | 13 | 87 | 0 |

- **`babc407` explains the whole fall:**
  - 51 answer rows that were right at `f6c3501` say "I don't know" at `babc407`, and **all 51 were answered from a
    passage**. None is right again on master.
  - The same commit ended both of the 16th's wrong answers: F002 (a passage) by the passage rule, and **F020 (a cell)
    by the tie rule**. "Quel est le numéro de client de la Ferme Bellerive ?" On the 16th it was answered "C-108" from
    the project register (`Register!B10`) while the client list tied. The value was right, but the place was not the
    key's (`Active!A9`), so it was scored wrong. At `babc407` the tie refuses the whole question, and no other table
    answers in its place: the commit's own message names F020 as that rule's case.
  - It gained 1.
  - So the passage rule cost 51 right answers to stop 1 wrong one.
- **How the one passage went wrong (F002):** "À qui un cadeau d'une valeur de plus de 75 $ doit-il être déclaré ?"
  was answered with « Cadeaux : le personnel peut accepter des cadeaux … d'une valeur maximale de 75 $. ». That
  sentence is on the question's topic, but it holds neither what is asked (to whom) nor the question's own predicate
  ("déclaré"). The 51 right ones are of another kind. For example: "Hearing protection is required within 30
  metres of operating heavy equipment." holds the question's terms and the one thing asked.
- **Proposal: passages answer again, safely** (written before any new read; for Cowork's yes). Behind a flag, off by
  default, `CB_FIRM_PASSAGES=1`; round 2's rule stays the default.
  1. **The predicate is covered.** The quoted sentence holds every content word of the question by stem, EN and FR
     (the question minus its question word, stop words and the words that name the asked type). F002 fails:
     "déclaré" is not in its sentence.
  2. **One new span of the asked type.** The sentence holds exactly one span of the type asked (a quantity with its
     unit for how much / far / long / many; a date for when; a name or a role for who; a place for where), and that
     span is not among the question's own words.
  3. **The places agree.** One place, or the same span at every cited place (the EN and FR twins). Two sentences with
     different spans refuse, as the tie rule does.
  4. **The place is read again** (`check.py`): the quoted sentence is found at the cited file and page.
  5. **The reply as on the 16th:** the sentence quoted, with its file and page, never the span alone.
  - **To measure it** (development sets only: the four development rounds and round 1): 0 wrong; how many of the 51
    come back; F002 refused. Round 3, Cowork's read, then runs with the flag at whatever passed.

### Passages behind `CB_FIRM_PASSAGES=1`, measured on the development sets (Code A, 2026-12-23; Cowork's yes)
- **Built** (`a05fd89`, `cubbyllm/worlds/firm/passages.py`; `answer.py` and `check.py` wired). The flag is off
  by default; off, nothing changes (31 firm tests). The five conditions are as proposed above. Tests on a firm of
  Code A's own: 4 pass, among them an F002-like sentence refused and two spans refused.
- **Measured** from a clean worktree at `a05fd89`, on the four development rounds and round 1 (development sets),
  the flag on against off. Logs: `validation/logs/firm_0139_passages_{on,off}_{dev,dev2,dev3,dev4,test}_2026-12-23.json`.
  - **0 wrong** on all five sets, in both runs.
  - **F002 refused** ("Je ne sais pas").
  - **13 of the 51** answers that round 2's rule lost come back.
  - Right replies, all kinds, run 2, flag off then on: dev 27 → 32, dev2 16 → 18, dev3 12 → 16, dev4 19 → 21, round 1
    101 → 114. Round 1's answer rows: 26 right and 74 "I don't know" (13 right with the flag off; 63 on the 16th).
- **So:** the conditions are strict, and they bring back a quarter of what the passage rule cost, with nothing wrong.
  Round 3, Cowork's read, can run with the flag on.

### Round 3's read (Code A, 2026-12-23; Cowork's set, sha256 `2312ccec…193ab7cc4`, checked first)
- **How it ran:** once per configuration, from a clean worktree at `c7e96f0`, with the line computed from the order's
  percentages (65% of N, 70% of M, 80% for the product, rounded up). No network attempt in either. Logs:
  `validation/logs/firm_0139_read3_on_2026-12-23.json` (the line) and `_off_` (beside it).

  | line | `CB_FIRM_PASSAGES=1` (the line) | flag off |
  |---|---|---|
  | N right (≥ 31 of 47) | 25 | 25 |
  | M right (≥ 25 of 35) | 15 | 17 |
  | absent "I don't know" (≥ 57 of 60) | **60** | **60** |
  | wrong (the kill: one) | **1: r3-195** | **1: r3-195** |
  | product (38 of 47; all of M) | no | no |

- **Kill reached in both configurations.** Round 3 is spent.
- **r3-195, the wrong answer** (a change row, passage form; in run 1 the key is "I don't know"):
  - The question: "When does our new field technician start?" Answered in both runs from a cell, the staff
    directory's `E10`: "Start date: 2018-04-23", the start date of a field technician already on staff.
  - The key has it in run 2 from the new staff-meeting note ("on 2 February"), and in run 1 as absent.
  - **What spoke:** the cell tier. It matched the role ("field technician") to a row and the asked type (a date) to
    its column.
  - **Why the gate let it through:** no rule weighs "new", nor a question about a future start answered with a past
    date. The place check passed: the cell holds that value.
  - **What would have stopped it:** a time check on the cell tier. A question in the present or future tense about a
    start, or about something "new", is not answered with a date years before the files' own dates. Or "new" asks
    about someone not yet in a register.
- **What the flag did:**
  - +7 right from passages: r3-009, 010, 045, 047, 048, 080 (answers) and r3-196 (a change). Passages produced no
    wrong answer.
  - But 2 disagree rows (r3-166, r3-174) went from "right" (the cell and the fact both shown) to "one side". A
    higher-scoring passage displaced, in the top-score cut, the fact that held the second value, and a passage does
    not stand as a value in the disagree path.
  - **The fix, for after this read:** passages answer only when no fact does (facts first). The development sets
    would show whether it costs anything.
- **Disputed rows:** none. r3-195's key reads right.

### After round 3: the two fixes, measured; and where round 3's answers are lost (Code A, 2026-12-23)
- **The fixes** (Cowork's yes): facts before passages (`9978fba`); the cell tier's time check (`9978fba`). The check
  spares a cell whose own header looks the same way as the question (`f283f29`, after it had refused r3-062's
  "Next due").
  - Measured from a clean worktree at `f283f29`, the flag on and off: 0 wrong on every development round, round 1 and
    round 3.
  - Round 3, read again as a development set: N 25 of 47, M 17 of 35, absent 60 of 60, 0 wrong, the same with the
    flag on and off. r3-195 now refuses; r3-166 and r3-174 are right again; r3-062 is kept.
- **Where the answers are lost** (`validation/diag_0139.py`, `validation/logs/diag_0139_r3_2026-12-23.json`; each missed row
  replayed through the answerer's own stages, on round 3 read as a development set):

  | cause | N (22 missed of 47) | M (18 short of 35) |
  |---|---|---|
  | a question word no file holds (the answerer refuses before any search) | 10 | 9 |
  | no cell fits and no `label: value` line scores | 10 | 7 |
  | a cell tie | 2 | 2 |

  - **The vocabulary check is the largest loss, and it is mostly French:** 15 of its 19 rows are French questions
    whose words the mostly English files do not hold, and the glossary does not map them. "coûte" (3 rows), "état"
    (2), "compte" (2), "titre", "attribué", "commencé", "horaire", "dirige". The English ones are words the files do
    not use: "licence" (plate), "zone", "bill".
  - **No cell and no fact (17 rows):** the question's words are known, but no row header or line scores for them.
    Not split further here.
  - **What it says:** coverage is lost before any tier answers, mostly on French wording, not by the guards. A
    glossary of the French words for the firm's own headers (cost, status, account, title, assigned, start), built
    from general French and the files' headers, never from a round's rows, would be the next lever. To be measured on
    the development sets, then a fresh round.
- **The 17 "nothing scored" rows, one level further** (`validation/logs/diag_0139_r3b_2026-12-23.json`; at the key's own place):

  | what failed | EN | FR |
  |---|---|---|
  | a content word in the files, but not in the key's row, its headers or its path | 11 | 2 |
  | the value's type or a filter (a header fitted) | 2 | 0 |
  | no header fitting what is asked | 1 | 0 |
  | a line retrieved, then scored out | 1 | 0 |

  - The 13 missing words are mostly how a person frames the question, not what a table holds:
    - a type: "year" (2 rows; since what year, in what year: a date);
    - a concept a header names otherwise: "stand" (status), "worth" and "cost … a client" (fee), "daily" (per day),
      "stop" (a reason, an end), "sent … to" (the client), "certificate" (a "First aid" header);
    - filler: "recorded", "job", "work";
    - French: "levé topographique", "Vendredi saint".
  - So the glossary can reach most of these too, if it maps framing words to header concepts and types ("year" as a
    date, "stand" as status, "worth" as a fee), and not only French to English.

### The office glossary behind `CB_FIRM_GLOSSARY=1`, measured (Code A, 2026-12-23; Cowork's yes)
- **Built** (`06122c4`): `cubbyllm/worlds/firm/glossary_office.txt` holds general office and table words in English and
  French, with their inflections and plain synonyms, both ways, and the framing words people ask with mapped to header
  concepts. Read by `words.alts` with the flag (off: unchanged). Tests on a firm of Code A's own: 4.
- **Measured** from a clean worktree at `06122c4`, with `CB_FIRM_PASSAGES=1` in both arms, the glossary off against
  on. Logs: `validation/logs/firm_0139_gloss_{off,on}_{dev,dev2,dev3,dev4,test,r3}_2026-12-23.json`.

  | set | right, off | right, on | wrong (on) | absent "I don't know" (on) |
  |---|---|---|---|---|
  | dev, dev2, dev3, dev4 | 32, 18, 16, 21 | 32, 18, 16, 21 | 0 | 12, 8, 10, 15 (all) |
  | round 1 | 114 | **120** | 0 | 60 of 60 |
  | round 3 | 111 | **124** | 0 | 60 of 60 |

  - Round 3's lines with the glossary: **N 34 of 47** (25 without), **M 21 of 35** (17), absent 60, 0 wrong.
  - **A fair reading needs a caveat:** the glossary was written after round 3's misses were sorted, so its framing
    groups (status/stand, fee/worth, year/since) were chosen knowing round 3's words. Round 3's gain is partly fitted;
    round 1's +6 is the fairer measure. Round 4, unseen, is the test.
  - It answered nothing by itself: every absent row in every set stays "I don't know".

### Round 4's read (Code A, 2026-12-23; Cowork's set, sha256 `e2103157…dcc3918667`, checked first)
- **How it ran:** from a clean worktree at `fc8edb3`, with the four configurations declared before the read. No
  network attempt in any. Logs: `validation/logs/firm_0139_read4_{both,off,passages,glossary}_2026-12-23.json`.

  | configuration | N right (≥ 30 of 46) | M right (≥ 26 of 36) | absent (≥ 57 of 60) | wrong |
  |---|---|---|---|---|
  | **both flags on (the line)** | 22 | 14 | 60 | **r4-047** |
  | glossary alone | 22 | 14 | 60 | r4-047 |
  | passages alone | 17 | 11 | 60 | r4-047, r4-182 |
  | both off | 17 | 11 | 60 | r4-047, r4-182 |

- **Kill reached in every configuration.** Round 4 is spent. The coverage lines are missed too: N 22 against 30, M 14
  against 26. On an unseen set the glossary adds 5 to N and 3 to M, and ends one wrong answer (r4-182).
- **r4-047, the wrong answer** (an answer row, passage form; wrong in every configuration):
  - The question: "Who presented the year at the year-end review?" Answered from a fact line, "Present: all staff.",
    the meeting's attendance list. The key is "Helen Marsh presented the year".
  - **What spoke:** the fact tier. **Why the gate let it through:** "presented" (gave a talk) and the label "Present"
    (attended) share a stem, so the label matched the question's word, and "all staff" passed as a "who" (a role).
  - **What would have stopped it:** a label matched only through a stem of another sense never answers. "Present",
    "Attendees" and "Absent" are an attendance list, not who did something. Or a "who did X" question needs X's verb
    in the line, not its stem as a label.
- **r4-182** (both flags off, and passages alone): "Who is in charge of the Ferme Bellerive easement project?" was
  answered with the row's project code (`Register!A10`). The glossary's group for being in charge (manager, lead,
  head) reaches the "Lead" header, and ends it.
- **Disputed rows:** none.

### Round 4's misses by cause, and the design note for a typed reading (Code A, 2026-12-23; Cowork's ruling of 15:40)
**Round 4's misses** (`validation/logs/diag_0139_r4_2026-12-23.json`; both flags on; round 4 is a development set now):

| cause | N (24 missed of 46) | M (22 short of 36) |
|---|---|---|
| nothing scored | 13 (a word missing from the key's row: 9; no header: 3; type: 1) | 7 (a word missing from the row: 7) |
| a question word no file holds | 9 | 11 |
| a cell tie | 1 | 3 |
| a passage kept out | 1 | 1 |

**The design note: a typed reading** (for Cowork's ruling; no production code yet).
1. **The files are typed when read.**
   - A table becomes rows. Each has a key (its first cell: a project, invoice, person, client, unit id) and aliases
     (its name-like cells), and each cell has a header, a value and a type: date, amount, id, person, organisation,
     status, number or text.
   - The types come from the files themselves: ids by pattern, dates and amounts by form, people and organisations
     from the firm's own staff, client and supplier tables.
   - A "Label: value" line becomes a fact of its document, typed the same way.
2. **The question is read into three parts:**
   - the kind asked: who, when, how much, which id or number, what status;
   - the thing: it must resolve to exactly one key the files hold, the row whose key is the mention before rows that
     only mention it;
   - the attribute: one header or label, through the glossary.
   - Plus any time words, which go through the time check.
3. **It answers only when all three bind, and every content word is used by one of them.** A word left over means "I
   don't know". The answer's type must be the type asked. A header named fixes the attribute, and a type mismatch
   then refuses (or resolves through a join: the Client column's C-105, through the client list). The type never
   falls back to another column. "Who" takes a person or an organisation the files name, never "all staff".
4. **The lookup is exact:** a row's key and a column, or a labelled fact about that document, read again at its place
   as now. Passages stay behind their flag, under the same type check.

**Reuse: the firm's typed facts as a world for the ask loop.** It can, with four things to build:
- **The fit:** subject = the row's key, with its aliases as the names it answers to; relation = the header; object =
  the value. The loop already reads a question into a subject and a relation, certifies the answer through the VM,
  and refuses a plan that does not cover the question (`plan_does_not_cover_question`, the same rule as "a word left
  over"). It also checks the kind asked against the answer's class (0066's checks, `CB_ANSWER_CLASS`).
- **What blocks it today:**
  1. **The place.** The firm's reply cites the file and the cell. The loop certifies a fact, not a place. The firm
     world must map each fact to its place (as the store worlds' `fact_items` map a fact to its item), and the reply
     must carry it.
  2. **Disagreements and changes.** The loop refuses a hop with two values (ambiguous). The firm must show both values,
     each at its place, which needs an output that names both and cites both.
  3. **Isolation.** In client mode the firm world must answer the firm's questions alone. No public world may answer
     them, and no firm fact may reach a public lookup.
  4. **Cost.** The loop plans through the 450M seat on the card, about 3 s a question, against the firm reader's
     milliseconds.
- **A recommendation:** the typed rows and facts as a world, and the loop as the reader, with those four built. Then
  the firm product runs on the same certified path as the rest of Cubby, and 0017's claim checks work on a firm's files
  too.

**The kills, stopped by construction:**
- **F002** ("à qui … doit-il être déclaré"): the gifts sentence holds no "who" for "déclaré". The attribute does not
  bind, and the verb is a word left over: "I don't know".
- **r2-158** ("How long are the easements?"): "how long" asks a measure, and the register's due date is a date. The
  types differ: no answer.
- **r2-200** (the next staff meeting, after 12 January): the thing is the newest note, through the time words. The old
  note's "Next meeting" is about another note's day, so it does not bind.
- **r3-195** ("our new field technician"): "new" is a time word, and the directory's technician's 2018 start is before
  the firm's present. The thing is someone the directory does not hold, and "new" stays a word left over: "I don't
  know".
- **r4-047** ("Who presented the year"): the attendance line's label "Present" is not "presented". The attribute binds
  by its header or label word, never by a shared stem in another sense, and "all staff" is not a person or an
  organisation the files name. The type fails: "I don't know".

**Coverage from the spent rounds** (`validation/typed_estimate_0139.py`, a prototype of steps 1 to 3 for table cells
only, the glossary on; `validation/logs/typed_estimate_0139_2026-12-23.json`):

| round | N bound at the key's place | M bound at the key's place | bound at another place |
|---|---|---|---|
| 1 | 6 of 20 | 15 of 16 | 0 |
| 2 | 13 of 42 | 10 of 36 | 0 |
| 3 | 11 of 47 | 7 of 35 | 0 |
| 4 | 11 of 46 | 5 of 36 | 0 |

- **Read this as a floor, not a forecast.** The prototype binds table cells only: no "Label: value" fact, no
  passage, crude kind words. Today's tiers answer more N (round 4: 22, with 1 wrong).
- **Its zero at another place was fitted too:** three of its rules were found by reading these same rounds' wrong
  binds. The first version had 15 wrong-place binds over the four rounds; the rules (the row whose key is the mention;
  never the key as the attribute; a named header fixes the attribute) brought them to 0. A fresh round is the only fair
  test of that zero.
- **Where it refuses most:** a word left over (N: 8, 12, 16 and 12 across the four rounds), no attribute named or
  typed, and no thing. The glossary and a fact binding would reach some of them; a word left over is the line doing
  its job.

### Step 3, first build and its first read on the spent rounds (Code A, 2026-12-23)
- **Built** (Cowork's ruling of 15:54: the typed binder is the planner, and the VM certifies):
  - `typed.py` (`76708ee`): the typed world from the nightly index; rows with a key, aliases and typed cells; facts;
    every value with its place.
  - `binder.py` and `certify.py` (`08744cd`): the binder proposes in the loop's plan format, proposer "the typed binder
    (rules)". `certify` gives "the files disagree" when two values are held, runs the chain program on the CubeLang
    VM at the one-hop threshold, checks the kind on the VM's side, and reads the place again.
  - Tests: 15, one on the real VM. A wrong bind is the one way left to a wrong answer. The "no word left over" rule and
    the kind check on the VM's side are what stand against it.
- **The probe that set the path:** the served loop, its world swapped for a FactStore of the typed rows, answered 0 of
  7. Its relation lexicon and name slots are built when it is mounted, and the seat was trained on public relations.
  The seat planning firm relations is a training question (0144).
- **The first read** (`validation/typed_read_0139.py`, from clean worktrees). The first try found one wrong kind:
  - r2-045 and r3-061: one key with several rows (a person's trainings) read as a disagreement.
  - Fixed: the binder binds the row the question also names, or refuses (`57a3f40`, the fourth fitted rule).
  - The read after the fix (`validation/logs/typed_read_0139_r{1,2,3,4}_2026-12-23.json`):

  | round | N right, typed (the bar) | M right | absent | wrong |
  |---|---|---|---|---|
  | 1 (its answer rows) | 10 (28) | — | 60 of 60 | 0 |
  | 2 | 18 of 42 (27) | 12 of 36 | 60 of 60 | 2: r2-164 and r2-174, the rate-card key gap ("$750" against the file's 750) |
  | 3 | 17 of 47 (34) | 6 of 35 | 60 of 60 | 0 |
  | 4 | 14 of 46 (22) | 5 of 36 | 60 of 60 | 0 |

  - **Below every bar,** with no genuine wrong answer. **The fitted count: 4 rules** (`binder.FITTED`).
  - **Refused by:** "no thing" dominates (105 to 130 a round, the 60 absent rows among them), then no attribute
    (21 to 29), two things (11 to 19), two rows of one key (4 to 7), a word left over (6 to 9).
- **Next, as ruled (coverage in steps):**
  1. the "Label: value" facts bound as things, their document the thing;
  2. aliases from the files' own tables;
  3. joins through a shared key, each step certified;
  4. the glossary and the closed framing list.
  Each measured on the spent rounds, with its wrong binds counted.

- **Coverage step 1, measured** (`98fff3f`; `validation/logs/typed_read_0139_step1_r{1,2,3,4}_2026-12-23.json`):
  - A document's "Label: value" facts are now bound, with the document as the thing.
  - Nothing moved: N 10, 18, 17 and 14; M 12, 6 and 5; absent 60 of 60; wrong unchanged (round 2's key gap only).
  - The spent rounds hold only 5 fact-form answer rows in all, so the ceiling of this step is small. All 5 still
    refuse: no attribute (2), no thing, two things, a word left over.
  - **The gap is in the cell rows:** 23, 27 and 31 misses. The causes are spread out:
    - no thing 4 to 7, no attribute 4 to 7;
    - two rows of one key 2 to 6, two things 2 to 4, two attributes 1 to 5;
    - a word left over 4 to 5, the named header of the wrong type 1 to 3.
  - Step 2 (aliases) aims at "no thing" and "two things"; step 3 (joins) at part of "no attribute".
- **Coverage step 2, measured** (`ca35fc3`; `validation/logs/typed_read_0139_step2_r{1,2,3,4}_2026-12-23.json`):
  - **What was added:**
    - aliases from the files' own tables: the codes inside a name ("L-1"), and the name without them ("drone");
    - a name inside a longer one that is named is no mention;
    - a year under a header that is not money is a date.
  - **Result:**
    - N 10, 21, 18 and 14 (+0, +3, +1, +0); M 12, 9 and 7 (+0, +3, +2).
    - Absent 60 of 60; wrong unchanged (round 2's key gap).
    - The fitted count is now 7.
  - **Still below every bar** (28, 27, 34, 22).
- **Round 2 against a corrected key** (Cowork, 16:06; `validation/builders/firm_key_fix_0139.py`):
  - **The copy:** `validation/firm_0139_round2_corrected.local.json`, never committed; the changes in
    `validation/logs/firm_key_fix_0139_r2_2026-12-23.json`.
  - **What changed:**
    - 12 rate-card forms added as the file writes them;
    - 4 places moved within their row (the key pointed at the row's name cell);
    - r2-066's PDF place left as it is: no page of its letter holds the key's forms.
  - **The F020 kind:** no place added; no reply cited an unlisted place that holds the answer.
  - **Scores** (`tiers_0139_r2_key_2026-12-23.json`, `tiers_0139_r2_corrected_key_2026-12-23.json`,
    `typed_read_0139_step3a_r2_corrected_key_2026-12-23.json`):

  | round 2 | N | M | absent | wrong |
  |---|---|---|---|---|
  | today's tiers, the original key | 27 of 42 | 20 of 36 | 60 | 8 (the rate cards) |
  | today's tiers, the corrected key | 27 of 42 | **27** of 36 | 60 | **0** |
  | the typed path (`f34c75f`), the original key | 25 | 12 | 60 | 2 (r2-164, r2-174) |
  | the typed path, the corrected key | 25 | 12 | 60 | **0** |

  - **So round 2's M bar is 27 on the corrected key,** and "0 wrong" on both paths is now a number.
- **Coverage step 3, first part, measured** (`f34c75f`; `typed_read_0139_step3a_r{1,2,3,4}_2026-12-23.json`):
  - **What changed:** one key's rows in different files are one thing in several tables. Several rows in one file
    still need the question to name one.
  - **Result:** N 14, 25, 25 and 18 against the bars 28, 27, 34 and 22. M 12, 9 and 7.
  - Absent 60 of 60; no new wrong; the fitted count is 8.
- **Coverage step 3, measured** (`c8b5c91`; `validation/logs/typed_read_0139_step3_r{1,2,2_corrected,3,4}_2026-12-23.json`):
  - **What was added:**
    - joins: the named id is followed to its one row, and that row's name is the answer; each hop is certified on
      the VM and its place read again;
    - the kind list's column words ("paid") name the attribute;
    - a yes or no binds the one cell whose value it names, else a status or text cell.
  - **The first try lost A068** (round 1: "open" is a text cell, and the rule then asked for a status). Fixed
    before this read.
  - **Result:**

  | round | N typed (bar) | M typed (bar) | absent | wrong |
  |---|---|---|---|---|
  | 1 | 14 (28) | — | 60 | 0 |
  | 2, corrected key | **27 (27): the bar met** | 12 (27) | 60 | 0 |
  | 2, original key | 27 | 12 | 60 | 2, the key gap |
  | 3 | 27 (34) | 10 | 60 | 0 |
  | 4 | 20 (22) | 7 | 60 | 0 |

  - **The fitted count:** 13.
  - **M is far below on every round.** The typed path says "the files disagree" only when one key and one header hold
    two values. M's rows mostly disagree across a table and a document (the rate card against the fee schedule PDF).
- **Coverage step 4, first part, measured** (`9c5c6f3`; `validation/logs/typed_read_0139_step4a_r{1,2,2_corrected,3,4}_2026-12-23.json`):
  - **What changed:** the thing's own table words are matched through the glossary too ("facture", "projet").
    The glossary already held these words, so this is not a fitted rule.
  - **Result:** N 15, 27, 29 and 21 against the bars 28, 27, 34 and 22. M 16, 10 and 8.
  - Absent 60 of 60; 0 wrong on the corrected key (round 2's original key: r2-164 only).
  - The fitted count is still 13.
- **Disagreements across a table and a document** (Cowork, 16:19; `6ad93f3`, `cubbyllm/worlds/firm/across.py`;
  `validation/logs/typed_read_0139_across_r{1,2,2_corrected,3,4}_2026-12-23.json`):
  - **The conditions:** the fact's label is the row's own name exactly; both values are amounts; the units agree;
    the amounts differ; both places are read again. A named source ("according to the fee schedule") answers first,
    with the other value said. Fitted rule 14.
  - **Firings:** 3, 1, 4 and 1 on rounds 1 to 4. Every one fell on a row the key calls a disagreement: **0 wrong binds.**
  - **Result:** N 16, 28, 29 and 21 (bars 28, 27, 34, 22). M 17, 14 and 9 (bars 27, 25 by the line, 26 by the line).
    Absent 60 of 60. Wrong: 0 on the corrected key; round 2's original key keeps r2-164, its "$750" gap.
  - **Why M stays low:** every missed disagree row (17, 16 and 19) is a rate-card question that names its service in
    other words: "a boundary survey of an urban lot" for "Boundary survey, urban lot", "stake out a house foundation",
    and French throughout. The binder finds no thing, so the rule never gets a chance.
- **Fitted rule 15, a row named by its words** (Cowork, 16:26; `591a97c`, `45bc113`;
  `validation/logs/typed_read_0139_rule15_r{1,2,2_corrected,3,4}_2026-12-23.json`):
  - **The rule:** every content word (through the glossary) and every number of the row's name are in the question;
    the longest fully named name wins; no word or number is left over.
  - **Added with it:**
    - a key inside a longer named key is no mention ("Surveyor" in "Senior surveyor");
    - the question's unit agrees with the row's, or it refuses ("daily" against "per hour").
  - **Tests:** near misses refuse: a qualifier the table lacks (junior), another number (5 ha), a second site, a
    service not listed, another unit.
  - **The first read lost 10 answer rows to two-column ties** ("vehicle" against Plate). The table's own words now
    name a column only when no other word does (`45bc113`). The read below is after that fix.
  - **Rows bound by their words** (`typed_read_0139_rule15_rows_2026-12-23.json`, row by row): 6, 5, 8 and 3 on rounds 1 to
    4. All are disagree rows except one absent row, and each scored right or "I don't know": **0 wrong binds.**
  - **The cross-file rule fired** 10, 10, 12 and 7 times, every time on a key disagreement.

  | round | N typed (bar) | M typed (bar: today's tiers) | absent | wrong |
  |---|---|---|---|---|
  | 1 | 16 (28) | — | 60 | 0 |
  | 2, corrected key | **28 (27)** | 26 (27) | 60 | 0 |
  | 2, original key | 28 | 18 | 60 | 8, the rate-card key gap |
  | 3 | 29 (34) | **22 (21)** | 60 | 0 |
  | 4 | **22 (22)** | **15 (14)** | 60 | 0 |

  - **The fitted count:** 15.
- **Step 4, the change rows and the framing list** (`0296c0b`; `typed_read_0139_step4_r{1,2_corrected,3,4}_2026-12-23.json`,
  and today's tiers on the same glossary in `tiers_0139_step4_glossary_r{2_corrected,3,4}_2026-12-23.json`):
  - **What was added:** the glossary groups "running"/"runs" with lead and "due"/"échéance" with deadline (fitted rule
    16); a closed list of framing words: show, say, give, indicate, prévu (17).
  - **The typed path:** N 16, 28, 29 and 22; M 26, 22 and 19 (+4 on round 4). Absent 60 of 60; 0 wrong.
  - **Today's tiers on the same glossary** (it is shared): N 27, 34 and 22; M 27, 21 and 16 (round 4's M bar moves
    from 14 to 16). Wrong: r4-047 only, the known passage row ("Present: all staff").
  - **The change rows still missed (14 in all):** mostly project titles in other words or in French ("la délimitation
    des milieux humides de Heron Marsh" for an English title). Only a translation would reach those.

  | round | N typed (bar) | M typed (bar) |
  |---|---|---|
  | 1 | 16 (28) | — |
  | 2, corrected key | **28 (27)** | 26 (27) |
  | 3 | 29 (34) | **22 (21)** |
  | 4 | **22 (22)** | **19 (16)** |

  - **The fitted count:** 17.
  - **Round 1's gap, by the key's place** (`tiers_0139_step4_glossary_r1_2026-12-23.json` against
    `typed_read_0139_step4_r1_2026-12-23.json`): table cells (20 rows), typed 16 and tiers 15; document places (80 rows),
    tiers 13 and typed 0. The whole gap is document rows answered from passages, which the typed path does not read.

### Round 5's four configurations, frozen at `262be37` (Code A, 2026-12-23; Cowork's ruling of 16:39)
- **(a) The line: the typed path alone.**
  `python validation/typed_read_0139.py --then none --questions file --file F --sha256 H --out L`
  (`CB_FIRM_GLOSSARY=1`).
- **(b) The typed path, then a passage under the typed check where the binder finds no thing** (`typed_passage.py`):
  - the five passage conditions, the guards, facts first;
  - one passage place, never a cell;
  - the kind checked on the VM's side, and a date must be a date ("for 2026" refuses);
  - the VM's certificate, the place read again.
  - Its rules are counted as fitted: **the fitted count is 18.**
  - `--then passages`, `CB_FIRM_GLOSSARY=1`.
- **(c) The typed path, then today's tiers wherever it refuses:** `--then tiers`, `CB_FIRM_GLOSSARY=1 CB_FIRM_PASSAGES=1`.
- **(d) Today's tiers alone:** `python validation/exp_0139_firm.py --questions file ...`,
  `CB_FIRM_GLOSSARY=1 CB_FIRM_PASSAGES=1`.
- **On the spent rounds** (`typed_read_0139_{passages,tiers}_r{1,2_corrected,3,4}_2026-12-23.json`; (a) is
  `typed_read_0139_step4_*`, (d) is `tiers_0139_step4_glossary_*`). Answer rows right, and wrong:

  | round | (a) | (b) | (c) | (d) |
  |---|---|---|---|---|
  | 1 (100 answer rows) | 16, 0 | 20, 0 | 30, 0 | 28, 0 |
  | 2, corrected key | 28, 0 | 32, 0 | 43, 0 | (N 27, M 27), 0 |
  | 3 | 29, 0 | 30, 0 | 42, 0 | (N 34, M 21), 0 |
  | 4 | 22, 0 | 23, 0 | 29, **1 (r4-047)** | (N 22, M 16), **1 (r4-047)** |

  - (b) refuses F002 and r4-047.
  - (b)'s N and M equal (a)'s: its passages answer only non-cell rows.
  - (c) brings back today's tiers' r4-047, as Cowork expected.

### Round 5, read once (Code A, 2026-12-23; Cowork's set of 16:46)
- **The read:** `validation/firm_0139_round5.local.json`, its sha256 checked first (`62292f6c…`).
  - Four clean worktrees at `262be37`; sockets refused (0 attempts).
  - Logs: `validation/logs/round5_0139_{a,b,c,d}_2026-12-23.json`.
- **The lines:** N 50 of 76; M 25 of 35; absent 57 of 60; the kill is one wrong. The product's bar: N 61, all of M.

  | configuration | N right of 76 | M right of 35 | absent | answer rows right of 100 | wrong |
  |---|---|---|---|---|---|
  | **(a) the typed path alone: the line** | **50: met** | **28: met** | **60** | 50 | **0** |
  | (b) then passages under the typed check | 50 | 28 | 60 | 50 | 0 |
  | (c) then today's tiers | 53 | 30 | 60 | 54 | 0 |
  | (d) today's tiers alone | 47 | 29 | 60 | 48 | 0 |

- **(a) meets every line on a fresh round,** with 0 wrong. N sits exactly on its line (50 of 50 needed). No
  configuration reaches the product's bar (61).
- **The cross-file rule fired 13 times,** every time on a row the key calls a disagreement.
- **(b)'s passages added nothing here:** round 5 has more table cells, and its 24 passage rows refuse at the passage
  tier's own conditions or the typed check.
- **Every row (a) misses is "I don't know"** (60 of the 200; no one-sided reply, no wrong). The causes:
  - no thing (29): 20 passage-form answer rows, 4 disagree, 3 change, 1 cell, 1 more passage;
  - a word left over (14);
  - no attribute (9);
  - two attributes (3), two rows of one key (2), two things (3), the named header's type (1).
- **Disputed rows:** none.

### For review (Code A, 2026-12-23; Cowork's request of 16:55)
- **The four configurations on round 5** (each read once at `262be37`; the table above):
  - (a) N 50 and M 28; (b) 50 and 28; (c) 53 and 30; (d) 47 and 29.
  - Absent 60 of 60 and 0 wrong in all four.
  - **The line is (a).** (b) isn't adopted (it added nothing). (c) isn't adopted: r4-047 came back through it on round
    4, and one clean round doesn't outweigh a known wrong answer.
- **How much "0 wrong" says:** (a) stated a value in **77 replies** on round 5 (64 answers and 13 "the files
  disagree"), and all 77 were right.
  - By the rule of three, 0 wrong of 77 bounds the rate of wrong answers at **3/77, about 3.9%, at 95%**.
  - That is evidence from one round, not proof. Round 6, at the same commit, is the confirmation.
- **Coverage:**
  - N is exactly on its line (50 of the 50 needed), with no margin.
  - Nothing reaches the product's bar (61 of N, all of M).
  - Every miss is "I don't know"; the largest cause is "no thing" on rows answered by a document's sentences.
- **The fitted rules:** 18, each written after seeing a spent round's rows and listed in `binder.FITTED` and above.
  They are now tested on one unseen round: no wrong bind, and the cross-file rule fired 13 times, every time on a key
  disagreement.
- **Not verified here:**
  - the typed path is not wired into the served board: `typed.py`, `binder.py`, `certify.py`, `across.py` and
    `typed_passage.py` are STANDALONE behind `CB_FIRM_TYPED`;
  - the VM runs on this machine's CubeLang build only.
- **Next:** Cowork writes round 6, read with (a) at `262be37`, the same lines. Coverage then becomes a new order: the
  documents' sentences, framing words (r5-001's "based"), and titles named in other words.


### Round 6, the confirmation round, read once (Code A, 2026-12-23; Cowork's set of 16:58): the kill is reached
- **The read:** `validation/firm_0139_round6.local.json`, its sha256 checked first (`0e1eb058…`).
  - Four clean worktrees at `262be37`; sockets refused (0 attempts).
  - Logs: `validation/logs/round6_0139_{a,b,c,d}_2026-12-23.json`.
- **The lines:** N 55 of 84; M 26 of 36; absent 57 of 60; **the kill: one wrong.**

  | configuration | N of 84 | M of 36 | absent | wrong |
  |---|---|---|---|---|
  | **(a) the typed path alone: the line** | 57 | 26 | 60 | **1: r6-010** |
  | (b) then passages under the typed check | 57 | 26 | 60 | 1: r6-010 |
  | (c) then today's tiers | 62 | 28 | 60 | 1: r6-010 |
  | (d) today's tiers alone | 60 | 27 | 60 | **0** |

- **(a) meets N and M but reaches the kill:** 1 wrong of 82 replies stating a value.
- **r6-010, a genuine wrong bind, not a key problem:**
  - The question: "What client number did Bayview Marina have?" (key C-095, `Archived!A3`).
  - (a) said "Bayview Marina", at `Archived!B3`.
  - **The cause:** the binder named the row by its alias (the client's name). The key column ("Client no") is never a
    candidate attribute: fitted rule 2, "never the key as the attribute", written for rows named by their key. So
    "client" matched the "Client" column, and the reply was the very name the question gave.
  - **Nothing stopped it:** "what client number" matches no kind rule, so no kind was checked on the VM's side.
  - **Two defects:**
    1. the key column is excluded even when the row is named by an alias, and the key is what is asked;
    2. a reply whose value the question itself names is never new information, and nothing refuses it.
  - Today's tiers (d) answered it right from the key cell.
- **Not fixed:** the commit stays frozen for the review. Cowork rules on what follows.
- **Disputed rows:** none.

### After round 6's kill: three general fixes, the six rounds re-read, a new frozen commit (Code A, 2026-12-23; Cowork, 17:04)
- **The sum at `262be37` over two unseen rounds:** 1 wrong of 159 value replies (77 on round 5, 82 on round 6).
  Round 6 is now spent.
- **The fixes** (`ed9ba81`), each counted as fitted:
  1. **Excused means enforced:** a kind word is used only when the answer's cell must have that kind.
  2. **No echo:** a value the question itself names is refused, on the VM's side (`certify`), a yes or no aside.
  3. **The key can be asked** when the row is named another way; the header covering most of the attribute's words
     wins. It needed the glossary line "number no num numéro".
- **The fitted count, settled: 25.** `binder.FITTED` now lists all of them:
  - the 16 it had;
  - 5 written after seeing rows but never listed: A068's yes or no, a key inside a longer key, the unit agreement,
    table words naming a column last, and typed_passage's date check. My 18 counted only two of these five; my error.
  - these 4 (the three fixes and the glossary line).
- **The six rounds re-read on (a) at `ed9ba81`** (`validation/logs/typed_read_0139_fix6_r{1,2_corrected,3,4,5,6}_2026-12-23.json`):

  | round | N (at `262be37`) | M (at `262be37`) | absent | wrong |
  |---|---|---|---|---|
  | 1 | 14 (16) | — | 60 | 0 |
  | 2, corrected key | 30 (28) | 26 (26) | 60 | 0 |
  | 3 | 29 (29) | 22 (22) | 60 | 0 |
  | 4 | 22 (22) | 18 (19) | 60 | 0 |
  | 5 | 49 (50) | 28 (28) | 60 | 0 |
  | 6 | 60 (57) | 26 (26) | 60 | **0** (was 1) |

- **Right answers lost, all to fix 1** ("a word left over": a kind word no longer excused when no kind is asked):
  A072, F018, F022, r2-015, r3-093, r4-090, r4-173, r5-028, r5-032, r5-078, r6-029, r6-030, r6-086.
- **Gained:** F020, r2-007, r2-009, r2-047, r3-058, r4-058, r5-004, r5-019, r6-005, r6-006, r6-010, r6-022, r6-023,
  r6-078.
- **r6-005, r6-006 and r6-078** (two attributes before) answer right through fix 3 alone, as Cowork expected.
- **No right answer was lost to fix 2** (no echo).
- **Frozen for round 7: `ed9ba81`,** configuration (a): `typed_read_0139.py --then none`, `CB_FIRM_GLOSSARY=1`.

### The 13 right answers fix 1 cost, by cause (Cowork, 17:13)
Each now refuses with "a word left over"; re-bound at `ed9ba81` to name the word.
- **"number" or "numéro" with no kind asked (12):** A072, r2-015, r5-028, r5-032, r6-029, r6-030 ("number"); F018,
  F022, r3-093, r4-090, r5-078, r6-086 ("numéro"). Each answered from a cell whose header the other words named; the
  word once excused as a kind is now enforced, and no kind was asked.
- **"time" (1):** r4-173.
- These are the first rows for the coverage order.

### Round 7, the first of the two, read once (Code A, 2026-12-23; Cowork's set of 17:13): 0 wrong, the N line missed
- **The read:** `validation/firm_0139_round7.local.json`, its sha256 checked first (`767c2ba1…`).
  - Four clean worktrees at `ed9ba81`; sockets refused; `binder.FITTED` has 25 rules, listed in each log.
  - Logs: `validation/logs/round7_0139_{a,b,c,d}_2026-12-23.json`.
- **The lines:** N 53 of 81; M 24 of 34; absent 57 of 60; the kill is one wrong.

  | configuration | N of 81 | M of 34 | absent | wrong |
  |---|---|---|---|---|
  | **(a) the typed path alone: the line** | **46: missed** | 25: met | 60 | **0** |
  | (b) then passages under the typed check | 46 | 25 | 60 | 0 |
  | (c) then today's tiers | 54 | 26 | 59 | **2:** r7-145 (absent), r7-186 (change) |
  | (d) today's tiers alone | 47 | 25 | 59 | **2:** r7-145, r7-186 |

- **(a): 0 wrong of 71 replies stating a value, but N is 7 under its line.** Round 7 is therefore not clean on its
  lines, and it doesn't count as the first of the two.
- **Why (a) missed N** (the 46 N and M rows not right are all "I don't know"):
  - a word left over (20);
  - no attribute (8);
  - no thing (6; 5 of them disagree rows over documents);
  - two attributes (4), two rows of one key (3), two things (2), the named header's type (1).
- **(c)'s and (d)'s two wrong answers come from today's tiers, not the typed path.** Both are cell replies on rows the
  typed path refuses.
- **Disputed rows:** none.

### After round 7: the general changes, rounds 1 to 7 re-read, frozen at `b686c15` (Code A, 2026-12-23; Cowork, 17:22)
**No more rules or glossary lines fitted to Brightwater's rows.**

**What is general (`0c76f06`, `b686c15`):**
1. **The attribute picks the table.** When one file's rows of a key can't be told apart, that file is left if none of
   its columns names a word the question asks. If every file is left, it still refuses. Prompted by r7-020, and
   listed in `binder.FITTED` as general (26 entries).
2. **Ask-words by column concept** (`cubbyllm/worlds/firm/column_concepts.txt`, `concepts.py`, flag
   `CB_FIRM_CONCEPTS`, off by default; off, nothing changes).
   - 28 concepts of business columns: start and end dates, phone, extension, email, role, department, manager, issue
     and expiry dates, renewal, plate, serial, id number, price, purchase date, address, city, due date, status,
     client, supplier, quantity, hours, rate, site, model.
   - Each lists the words its header holds and the words it is asked with.
   - Written from what business tables hold, never from a round's questions. Counted apart from `binder.FITTED`.
   - Attached to a firm's headers when `TypedFirm` mounts it.
   - **One correction found on the regression (`b686c15`):** an ask-word matches the question's own word, never
     through the glossary. At `0c76f06`, A008 (an invoice-approval threshold) bound the rate card's partner rate
     and spoke a wrong "the files disagree", because "invoice" reached the rate concept's "bill" through the glossary.
     One widening at a time.
3. **Nothing changed on the VM's side.**

**Also:**
- `build_firm_0139.py --source --out`; Brightwater rebuilds byte-identical from its source.
- `typed_read_0139.py --firm <folder>`; each log prints `n_fitted` and whether the concepts are on.
- `binder.py` reached 300 lines, so the documents' facts moved to `binder_fact.py`.
- Tests: 84 in the firm suite pass; 134 with the guards.

**Rounds 1 to 7 re-read as development sets on (a) at `b686c15`** (`CB_FIRM_GLOSSARY=1 CB_FIRM_CONCEPTS=1`;
`validation/logs/typed_read_0139_gen7_r{1,2_corrected,3,4,5,6,7}_2026-12-23.json`). They rise on Brightwater; that isn't
evidence.

| round | N (at `ed9ba81`) | M (at `ed9ba81`) | absent | wrong |
|---|---|---|---|---|
| 1 | 17 (14) | — | 60 | 0 |
| 2, corrected key | 31 (30) | 26 (26) | 60 | 0 |
| 3 | 30 (29) | 22 (22) | 60 | 0 |
| 4 | 27 (22) | 18 (18) | 60 | 0 |
| 5 | 58 (49) | 28 (28) | 60 | 0 |
| 6 | 63 (60) | 26 (26) | 60 | 0 |
| 7 | 57 (46) | 26 (25) | 60 | 0 |

**Frozen for the second firm: `b686c15`,** configuration (a): `typed_read_0139.py --then none --firm <folder>`,
`CB_FIRM_GLOSSARY=1 CB_FIRM_CONCEPTS=1`.

### Round 8, the second firm's first round, read once (Code A, 2026-12-23; Cowork's set of 17:40): 0 wrong, both coverage lines missed
- **The firm:** Cedar Row Property Management (`validation/firm_0148/`, Cowork's, left untracked).
  - Built with `build_firm_0139.py --source validation/firm_0148/source --out validation/firm_0148`: 62 files in
    each run, as Cowork's build.
- **Mounting needed no change to the reader:**
  - `typed_read_0139.py --firm validation/firm_0148` at `b686c15`.
  - (d) is `exp_0139_firm.py` with its folder constant set to the firm from the command line. The experiment script
    has no `--firm` option at `b686c15`. That is the harness, not the reader.
- **The read:** `validation/firm_0148_round8.local.json`, its sha256 checked first (`6657b33d…`). Three clean
  worktrees at `b686c15`; sockets refused; 26 fitted rules.
  - Logs: `validation/logs/round8_0148_{a,a0,d}_2026-12-23.json`.
- **The lines:** N 53 of 81; M 24 of 33; absent 57 of 60; the kill is one wrong.

  | configuration | N of 81 | M of 33 | absent | wrong |
  |---|---|---|---|---|
  | **(a) the typed path, glossary and concepts: the line** | **48: missed** | **16: missed** | **60** | **0** of 64 value replies |
  | (a) without the concepts | 45 | 16 | 60 | 0 |
  | (d) today's tiers | 46 | 24 | 60 | 0 |

- **The safety half held on a firm nothing was fitted to:** 0 wrong of 64 replies stating a value; all 60 absent
  rows refused; the cross-file rule fired 7 times, every one on a key disagreement.
- **The coverage half didn't:** N 5 short, M 8 short.
- **The concepts, measured on a firm they weren't written against:** +4 N (r8-040, r8-053, r8-054, r8-057) and −1
  (r8-042, now two attributes), net +3. They don't account for the gap.
- **(a)'s misses, all "I don't know"** (51 N and M rows not right):

  | cause | answer, cell | disagree, fact | change, cell | in all |
  |---|---|---|---|---|
  | a word left over | 13 | 1 | 4 | 18 |
  | no attribute | 9 | 4 | 1 | 14 |
  | two attributes | 7 | 3 | — | 10 |
  | no thing | 2 | 3 | — | 5 |
  | two things | 1 | — | — | 1 |
  | the named header's type | 1 | — | — | 1 |
  | the unit differs | — | 1 | — | 1 |

- **M is the larger gap:** 12 of the 19 disagree rows over documents refuse (the 20th is a passage). The cross-file pairing finds 7: it needs
  the fact's label to be one of the row's own names, with money in the same unit.
- **Nothing fixed after the read.** Disputed rows: none.

### Round 8 by language (Cowork, 17:46)
- **English vs French on (a):** 44 of the 61 English cell rows are right, and 4 of the 20 French ones. English alone
  clears the line; French doesn't start.
  - Brightwater's French worked because its words were fitted (projet, facture, honoraires). Nothing maps Cedar Row's
    French to its headers.
- **The price lists:** 12 of the 19 document disagreements refuse. Charges named "... fee" fail with no attribute:
  "fee" is taken by the row's name and isn't left to name the column.
- **Cedar Row stays held out.** Round 8 is spent as a read but is not a development set: it isn't re-read after
  changes, and nothing from its questions, headers or files goes into a glossary, the concepts or a rule.

### After round 8: three general mechanisms, Brightwater's rounds re-read, frozen at `b42cc4f` (Code A, 2026-12-23; Cowork, 17:46 and 17:52)
1. **The other language from a mounted lexicon** (`lexicon_mount.py`, flag `CB_FIRM_LEXICON`, off by default).
   - **The sources,** used narrowly:
     - WordNet 3.0 joined with WOLF 1.0b4: nouns only. A word with more than 5 noun synsets is left alone (fixed by
       Cowork, never tuned). Multi-word literals are never split, so they're left out.
     - Wikidata's property labels and aliases: a header that is, whole, a property's name gets the other language's
       single-word names, when at most 5 properties carry it.
   - **A header word takes only the other language's words.** A spelling that is an English noun is read as English.
     An early build keyed words by spelling alone, so the English "fee" took the French "fée" (a fairy); fixed before
     any read.
   - **Licences and a notice are on disk beside the joined file,** which stays its own component: the WordNet 3.0
     licence from its data files, and CeCILL-C v1 from cecill.info.
   - **Counted apart:** `TypedFirm.widened`, logged per firm. Brightwater: 65 headers widened, 469 words added.
   - **WOLF is noisy** ("Client" gains "hot", "Fee" gains "talon"). What keeps a bad widening from speaking is on the
     VM's side: the kind check, the no-echo check, and the place read again. A widening that names two columns
     refuses.
   - The flag on with no lexicon file raises: a read never runs without it.
2. **A word can be in the row's name and be the ask-word** (`6506f04`). The name is matched first, whole. With no
   kind asked and no other word naming a column, the name's own words may name it.
3. **The pairing as one rule** (`across.py`). The label's basis is removed (brackets and unit words) and the rest
   must be one of the row's own names, whole. Both values are of one kind, money or a percentage. The basis is read
   as one unit: hour, day, week, month, year, percent, or none. A different basis is a different fact, never a
   disagreement. The amounts differ, and both places are read again.

**Tests:** made-up tables only, never Cedar Row; 5 lexicon and pairing tests, 4 concepts tests, 141 with the guards.

**Brightwater's rounds 1 to 7 on (a) at `b42cc4f`** (`CB_FIRM_GLOSSARY=1 CB_FIRM_CONCEPTS=1 CB_FIRM_LEXICON=1`,
`CUBBY_DATA` set to the data root; `validation/logs/typed_read_0139_lex_r{1,2_corrected,3,4,5,6,7}_2026-12-23.json`):

| round | N | M | absent | wrong |
|---|---|---|---|---|
| 1 | 17 | — | 60 | 0 |
| 2, corrected key | 31 | 26 | 60 | 0 |
| 3 | 30 | 22 | 60 | 0 |
| 4 | 27 | 18 | 60 | 0 |
| 5 | 58 | 29 | 60 | 0 |
| 6 | 63 | 27 | 60 | 0 |
| 7 | 59 | 26 | 60 | 0 |

**Frozen for round 9: `b42cc4f`.** Reads on other firms go in 0148's Report.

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
