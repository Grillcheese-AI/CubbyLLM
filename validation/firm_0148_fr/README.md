# Order 0148's third test firm (French-first)

Paysages Laforêt inc., de Val-Marceau, is invented for this order: a small landscaping and snow-removal company
with eleven staff. Every person, client, supplier, number, place and address in it is made up (phone numbers are
555-01xx, email domains end in `.example`). Nothing comes from a real firm or client.

It exists to test the firm-files reader on French files it was not built on: French headers, sheet names and
documents, with two letters, one policy and one meeting note in English. It was written by Cowork, who has not read
the reader's code.

- `source/`: the firm's text, in the same format as `validation/firm_0139/source/` (`tables.json` is written by
  `source/make_tables.py`; `firm.json` gives the protected PDF's password; `binary/` holds the two skipped files).
- Build it with `python validation/builders/build_firm_0139.py --source validation/firm_0148_fr/source --out
  validation/firm_0148_fr`. Each run has 62 files: 14 DOCX, 14 PDF (two of them skipped), 8 XLSX, 8 CSV, 12 MD and 6 TXT.
  - It includes a policy in French and in English, two price lists that disagree on 20 rates (the price list PDF
    and the rate grid XLSX), a scanned PDF and a password-protected PDF.
  - Run 2 changes one cell in each of the contract register's 20 rows, removes one meeting note
    (`reunions/2025-02-11_reunion_direction.md`) and adds one (`reunions/2026-01-13_reunion_equipe.md`).
- The question rounds are git-ignored (`validation/firm_0148_round*.local.json`) and are checked with
  `python validation/builders/firm_round_check.py <set> --firm validation/firm_0148_fr`.
