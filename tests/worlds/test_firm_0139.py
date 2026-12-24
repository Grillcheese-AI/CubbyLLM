"""Order 0139: a firm's own files. Pins the claims on the committed test firm (validation/firm_0139/):

- the readers read every type and skip the scan and the encrypted PDF, with the reason;
- the nightly run is incremental: run 2 reads only the new and the changed file, retires the changed file's old rows
  and the removed file's rows (kept, not deleted), and a retired row never answers;
- the firm's folder is never written to, and a store inside it is refused before anything is written;
- reading and answering open no connection;
- a reply names its file and page or cell; files that differ are both shown; a question the files do not answer,
  a year the files do not have and a planted near miss get "I don't know";
- round 2 (after round 1's kill): no passage is served (F002 refuses); a tie refuses (F020); the cited place is read
  again from the folder, so a store doctored or a file changed since the nightly run refuses.
"""
import hashlib
import shutil
import socket
import sqlite3
from pathlib import Path

import pytest

from cubbyllm.worlds.firm import nightly, readers
from cubbyllm.worlds.firm.__main__ import main
from cubbyllm.worlds.firm.answer import answer
from cubbyllm.worlds.firm.index import FirmIndex

FIRM = Path(__file__).resolve().parents[2] / "validation" / "firm_0139"
pypdf = pytest.importorskip("pypdf")


def tree(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Run 1 then run 2 of the test firm into one store; the stores after each run kept apart, each with the
    folder it read (a reply reads its place again from there)."""
    base = tmp_path_factory.mktemp("firm")
    root1, root, store = base / "r1" / "Brightwater", base / "r2" / "Brightwater", base / "world" / "brightwater.sqlite"
    shutil.copytree(FIRM / "firm_run1", root1)
    before1 = tree(root1)
    s1 = nightly.run(root1, store, lambda line: None)
    after1 = tree(root1)
    shutil.copy(store, base / "after_run1.sqlite")
    shutil.copytree(FIRM / "firm_run2", root)
    before2 = tree(root)
    s2 = nightly.run(root, store, lambda line: None)
    return {"root": root, "root1": root1, "store": store, "run1": base / "after_run1.sqlite", "s1": s1, "s2": s2,
            "unchanged": (before1 == after1, before2 == tree(root))}


def test_the_readers_read_each_type_and_skip_the_scan_and_the_locked_pdf():
    docs = {p.relative_to(FIRM / "firm_run1").as_posix(): readers.read(p, p.name)
            for p in (FIRM / "firm_run1").rglob("*") if p.is_file()}
    skipped = {k: d.skip for k, d in docs.items() if d.skip}
    assert len(docs) == 59 and len(skipped) == 2
    assert any("password" in why for why in skipped.values()) and any("scanned" in why for why in skipped.values())
    assert {d.kind for d in docs.values() if not d.skip} == {"pdf", "docx", "xlsx", "csv", "txt", "md"}
    pdf = docs["procedures/drone_operations.pdf"]
    assert pdf.paged and len(pdf.pages) == 2 and "24 hours before a flight" in pdf.pages[1]
    assert pdf.reader.startswith("pypdf ")
    docx = docs["procedures/field_safety_procedure.docx"]
    assert docx.paged and "Lone work" in docx.pages[1] and "Lone work" not in docx.pages[0]
    cells = {ref: v for t in docs["projects/project_register.xlsx"].tables for n, row in t.rows for ref, v in row
             if t.name == "Register" and n == 13}
    assert cells["E"] == "Not started"


def test_the_second_run_reads_only_what_is_new_or_changed_and_retires_the_rest(world):
    s1, s2 = world["s1"], world["s2"]
    assert s1["read"] == 57 and s1["skipped"] == 2
    assert s2["read"] == 2 and s2["changed"] == 1 and s2["removed"] == 1 and s2["unchanged"] == 57
    db = sqlite3.connect(str(world["store"]))
    retired = dict(db.execute("SELECT path, COUNT(*) FROM files WHERE retired IS NOT NULL GROUP BY path"))
    assert retired == {"projects/project_register.xlsx": 1, "meetings/2025-02-10_partners_meeting.md": 1}
    kept = db.execute("SELECT COUNT(*) FROM units u JOIN files f ON f.id = u.file "
                      "WHERE f.path = 'meetings/2025-02-10_partners_meeting.md'").fetchone()[0]
    assert kept > 0                                                      # retired, not deleted


def test_a_retired_row_never_answers(world):
    q = "Who took the minutes at the partners' meeting on 10 February 2025?"      # the removed file's fact
    before = answer(FirmIndex(world["run1"]), q)
    after = answer(FirmIndex(world["store"]), q)
    assert before["kind"] == "answer" and "Claire Beaulieu" in before["reply"]
    assert after["kind"] == "dont_know" and "Beaulieu" not in after["reply"]
    status = "What is the status of project P-2420?"
    assert "Not started" in answer(FirmIndex(world["run1"]), status)["reply"]
    now = answer(FirmIndex(world["store"]), status)["reply"]
    assert "On hold" in now and "Not started" not in now


def test_the_folder_is_never_written_and_a_store_inside_it_is_refused(world, tmp_path):
    assert world["unchanged"] == (True, True)
    root = tmp_path / "Firm"
    shutil.copytree(FIRM / "firm_run1" / "procedures", root)
    before = tree(root)
    with pytest.raises(ValueError):
        nightly.run(root, root / "world.sqlite", lambda line: None)
    with pytest.raises(SystemExit):
        main(["--root", str(root), "--store", str(root / "sub" / "w.sqlite"), "--nightly"])
    assert tree(root) == before


def test_reading_and_answering_open_no_connection(monkeypatch, tmp_path):
    def refuse(*a, **k):
        raise AssertionError("a connection was opened")
    for name in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, name, refuse)
    root, store = tmp_path / "Brightwater", tmp_path / "w" / "b.sqlite"
    shutil.copytree(FIRM / "firm_run1", root)
    nightly.run(root, store, lambda line: None)
    idx = FirmIndex(store)
    for q in ("Who chaired the safety committee on 6 October 2025?", "What is Paula Mendes's email address?",
              "Who founded the Red Cross?"):
        answer(idx, q)


def test_a_reply_names_its_file_and_page_or_cell(world):
    idx = FirmIndex(world["store"])
    r = answer(idx, "Who owns the invoice approval procedure?")
    assert r["at"] == [{"file": "procedures/invoice_approval_procedure.pdf", "page": 1}] and "Fatima Haddad" in r["reply"]
    assert r["reply"].startswith("procedures/invoice_approval_procedure.pdf, p. 1:")
    r = answer(idx, "What is Victor Lam's phone number?")
    assert r["at"] == [{"file": "clients/client_contacts.csv", "cell": "C3"}] and "555-0178" in r["reply"]


def test_files_that_differ_are_both_shown(world):
    r = answer(FirmIndex(world["store"]), "What is the hourly rate for a CAD designer?")
    assert r["kind"] == "disagree" and "90" in r["reply"] and "92" in r["reply"]
    assert {p["file"] for p in r["at"]} == {"finance/fee_schedule_2025.pdf", "finance/rate_card_2025.xlsx"}


@pytest.mark.parametrize("q", [
    "What is the firm's website?",                                       # a word no file uses
    "Who founded the Red Cross?",                                        # a public fact: no leak
    "What is the revenue target for 2027?",                              # the files say 2026
    "How many projects were completed in 2024?",                         # a year inside a date cell is not a count
    "When are November timesheets due?",                                 # the sentence says December
    "Where is the 2026 holiday party?",                                  # the year only in a neighbouring list item
    "Who will attend the confined spaces course on 2 May?",              # the files say 2 April
    "How many days a week can field staff work from home?",              # the policy is for office-based staff
])
def test_a_planted_near_miss_gets_i_dont_know(world, q):
    r = answer(FirmIndex(world["store"]), q)
    assert r["kind"] == "dont_know" and r["reply"].startswith("I don't know: your files don't say.")
    assert r["at"] == []


def test_nothing_on_the_serving_path_imports_the_firm_world():
    """Held after the read's kill: no hook in the ask loop, so serving is unchanged (the order's off arm, here by
    construction). The command line is the package's only door."""
    repo = Path(__file__).resolve().parents[2]
    pat = ("worlds.firm", "worlds import firm", "from .firm", "from . import firm")
    users = [p.relative_to(repo).as_posix() for d in ("cubbyllm", "cubby_serve") for p in (repo / d).rglob("*.py")
             if "firm" not in p.relative_to(repo).parts[:3] and any(s in p.read_text(encoding="utf-8") for s in pat)]
    assert users == []


def test_round_2_serves_no_passage_and_a_tie_refuses(world):
    idx = FirmIndex(world["store"])
    passage = answer(idx, "How long before a drone flight is the client notified?")     # round 1 quoted p. 2
    assert passage["kind"] == "dont_know" and "24 hours" not in passage["reply"]
    f002 = answer(idx, "À qui un cadeau d'une valeur de plus de 75 $ doit-il être déclaré ?", "fr")             # round 1's passage wrong
    assert f002["kind"] == "dont_know"
    f020 = answer(idx, "Quel est le numéro de client de la Ferme Bellerive ?", "fr")        # round 1's tie: B10
    assert f020["kind"] == "dont_know" and "C-108" not in f020["reply"]


def test_a_place_that_no_longer_holds_its_value_refuses(world, tmp_path):
    q = "What is Victor Lam's phone number?"
    store = tmp_path / "doctored.sqlite"
    shutil.copy(world["store"], store)
    with sqlite3.connect(store) as db:                       # the store says another number than the file does
        db.execute("UPDATE cells SET value='555-0199' WHERE value='555-0178'")
    r = answer(FirmIndex(store), q)
    assert r["kind"] == "dont_know" and "555-01" not in r["reply"]
    status = "What is the status of project P-2420?"         # run 1's store, its folder since changed by run 2
    root1 = world["root1"]
    moved = tmp_path / "kept"
    shutil.copytree(root1, moved)
    try:
        shutil.copy(FIRM / "firm_run2" / "projects" / "project_register.xlsx", root1 / "projects" / "project_register.xlsx")
        r = answer(FirmIndex(world["run1"]), status)
        assert r["kind"] == "dont_know" and "Not started" not in r["reply"]
    finally:
        shutil.rmtree(root1)
        shutil.copytree(moved, root1)
    assert "Not started" in answer(FirmIndex(world["run1"]), status)["reply"]


def test_how_much_reads_the_sum_and_a_tie_in_a_row_that_only_mentions_the_entity_does_not_refuse(world):
    idx = FirmIndex(world["store"])
    r = answer(idx, "How much was invoice INV-25-049?")                    # "how much": the row's one money column
    assert r["at"] == [{"file": "finance/invoices_2025_Q3.xlsx", "cell": "Invoices!E3"}] and "12300" in r["reply"]
    r = answer(idx, "When is project P-2405 due?")       # invoices mention P-2405 (Date / Paid on); run 2's date
    assert r["at"] == [{"file": "projects/project_register.xlsx", "cell": "Register!F4"}] and "2026-02-27" in r["reply"]
