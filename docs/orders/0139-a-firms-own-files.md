# 0139 — A firm's own files: read a folder overnight, answer from it with the file and page, or say "I don't know"
status: in progress (Code B, 2026-12-16: the test firm and its 200 questions first, committed before any build) · open (taker: Code B)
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

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
