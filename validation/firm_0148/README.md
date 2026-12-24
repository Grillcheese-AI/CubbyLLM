# Order 0148's test firm (the second firm)

Cedar Row Property Management Inc. of Eastmere is invented for this order: a small property manager with nine staff,
five buildings and forty units. Every person, tenant, owner, vendor, number and address in it is made up (phone
numbers are 555-01xx, email domains end in `.example`). Nothing comes from a real firm, tenant or owner.

It exists to test the firm-files reader on files it was not built on: another trade, other tables and headers,
other documents. It was written by Cowork, who has not read the reader's code.

- `source/`: the firm's text, in the same format as `validation/firm_0139/source/`. Documents are
  `=== <path> ===` blocks with `---page---` between pages; `tables.json` holds the spreadsheets and CSVs (written
  by `source/make_tables.py`); `run2.json` lists what changes between the runs; `firm.json` gives the protected
  PDF's password; `binary/` holds the two files a reader must skip, made once.
- Build it with `python validation/builders/build_firm_0139.py --source validation/firm_0148/source --out
  validation/firm_0148`. Each run has 62 files: 14 DOCX, 14 PDF (two of them skipped), 8 XLSX, 8 CSV, 12 MD and 6 TXT.
  - It includes a policy in English and in French, two price lists that disagree on 20 charges (the tenant fee
    sheet PDF and the tenant charges XLSX), a scanned PDF and a password-protected PDF.
  - Run 2 changes one cell in each of the lease register's 20 rows, removes one meeting note
    (`meetings/2025-02-12_owners_call.md`) and adds one (`meetings/2026-01-14_team_meeting.md`).
- The question rounds are git-ignored (`validation/firm_0148_round*.local.json`), in round 3's format, and are
  checked with `python validation/builders/firm_round_check.py <set> --firm validation/firm_0148`.
