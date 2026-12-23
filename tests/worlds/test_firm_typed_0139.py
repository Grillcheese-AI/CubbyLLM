"""Order 0139 step 3: the firm's files typed when read: rows keyed by their first cell with aliases, each cell typed
from the files themselves, facts typed the same way, every value with its place, two values a disagreement. On a firm
written for this, never a round's rows."""
import pytest

from cubbyllm.worlds.firm import nightly
from cubbyllm.worlds.firm.index import FirmIndex
from cubbyllm.worlds.firm.typed import TypedFirm


@pytest.fixture()
def typed(tmp_path):
    root = tmp_path / "Ridgeway"
    for d in ("hr", "clients", "projects", "procedures"):
        (root / d).mkdir(parents=True)
    (root / "hr" / "staff_directory.csv").write_text("Name,Role,Start date\nNora Lind,Surveyor,2019-03-04\n", encoding="utf-8")
    (root / "clients" / "client_list.csv").write_text("Client,Name,Contact\nC-201,Alder Mills,Paul Ree\n", encoding="utf-8")
    (root / "projects" / "register.csv").write_text(
        "Project,Title,Client,Lead,Status,Fee (CAD)\nR-11,Canal bank survey,C-201,Nora Lind,In progress,4200\n"
        "R-12,Mill road staking,C-201,Nora Lind,Complete,1800\n", encoding="utf-8")
    (root / "projects" / "fees_note.csv").write_text("Project,Fee (CAD)\nR-11,4500\n", encoding="utf-8")
    (root / "procedures" / "notes.md").write_text("# Notes\n\nOwner: Nora Lind\n", encoding="utf-8")
    store = tmp_path / "store.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    yield TypedFirm(idx)
    idx.close()


def test_rows_are_keyed_with_aliases_and_every_cell_typed_with_its_place(typed):
    rows = typed.row_of("R-11")
    assert {x["file"] for x in rows} == {"projects/register.csv", "projects/fees_note.csv"}   # keyed in two files
    r = [x for x in rows if x["file"] == "projects/register.csv"][0]
    assert "canal bank survey" in r["aliases"]
    types = {c["header"]: c["type"] for c in r["cells"]}
    assert types == {"Project": "id", "Title": "text", "Client": "id", "Lead": "person", "Status": "status",
                     "Fee (CAD)": "amount"}
    assert {c["header"]: c["place"]["cell"] for c in r["cells"]}["Lead"] == "D2"


def test_people_and_organisations_come_from_the_firms_own_tables(typed):
    assert "nora lind" in typed.people and "alder mills" in typed.orgs


def test_facts_are_typed_with_their_document_and_page(typed):
    f = [x for x in typed.facts if x["label"] == "Owner"][0]
    assert (f["value"], f["type"], f["place"]["file"]) == ("Nora Lind", "person", "procedures/notes.md")


def test_two_values_for_one_key_and_header_are_a_disagreement_never_a_pick(typed):
    vals = typed.values("R-11", "Fee (CAD)")
    assert sorted(v["value"] for v in vals) == ["4200", "4500"] and typed.disagree("R-11", "Fee (CAD)")
    assert not typed.disagree("R-12", "Fee (CAD)")
