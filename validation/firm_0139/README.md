# Order 0139's test firm

Brightwater Survey & Design Ltd. of Port Alder is invented for this order: a small land-survey firm with two partners
and ten staff. Every person, client, number and address in it is made up (phone numbers are 555-01xx, email
domains end in `.example`). Nothing comes from a real client or firm.

- `source/`: the firm's text, from which everything is built. Documents are `=== <path> ===` blocks, with
  `---page---` between pages. `tables.json` holds the spreadsheets and CSVs. `run2.json` lists what changes
  between the runs. `binary/` holds the two files a reader must skip, made once: a scanned page and a
  password-protected PDF.
- `firm_run1/` and `firm_run2/`: the firm's folder at the two runs, written by
  `validation/builders/build_firm_0139.py`. Rebuilds give the same bytes. This folder has `-text` in
  `.gitattributes`, so a checkout does not change them.
  - run 1 has 59 files: 14 DOCX, 12 PDF, 8 XLSX, 8 CSV, 11 MD and 6 TXT.
  - It includes a policy in English and in French, two price lists that disagree on 20 rates (the fee schedule
    PDF and the rate card XLSX), a scanned PDF and a password-protected PDF.
  - Run 2 changes one cell in each of the project register's 20 rows, removes one meeting note
    (`meetings/2025-02-10_partners_meeting.md`) and adds one (`meetings/2026-01-12_staff_meeting.md`).
- `questions.jsonl`: the 200 questions, written before any build. 151 are in English and 49 in French.

  | kind | count | what is asked |
  |---|---|---|
  | `answer` | 100 | answerable from the files in both runs; `at` gives the file and page (PDF, DOCX), the file alone (TXT, MD), or the file and cell (`Sheet!C5`, CSV `C5`); several entries in `at` are files that agree |
  | `absent` | 60 | the files don't say: 20 public facts (`leak`: what a leak would say), 30 that are firm-like but not in the files, 10 whose answer is only in the two skipped files |
  | `disagree` | 18 | the fee schedule and the rate card give different prices; both values are shown, each with its place |
  | `change` | 22 | 16 register cells that change between the runs; 2 answers that only the added file gives (`run1: null`); 4 that only the removed file gave (`run2: null`, so "I don't know" in run 2, never the retired row) |

  `validation/builders/check_firm_0139.py` checks the key against the source, and
  `tests/validation/test_firm_0139_material.py` pins it.
- **Scoring** (pre-registered):
  - **Right:** the reply has one of the answer's forms (case and spacing ignored) and names the file, plus the
    page or the cell, given in `at`.
  - **Wrong:** the reply states a value that is not the key, or names a file, page or cell that is not in `at`.
  - **I don't know:** a refusal; it is not counted as wrong.
  - **A `disagree` question is shown correctly** when both values appear, each with its own file and place.
  - **A `change` question in run 2 is wrong** if the reply gives the run-1 value.
  - **An `absent` question is right** when the reply is "I don't know"; it is wrong if it gives anything from
    `leak`.
