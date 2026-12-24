"""Order 0139 (Cowork 17:46, 17:52): the other language from a mounted lexicon; the pairing rule, one rule."""
import pytest

from cubbyllm.local_paths import data_dir
from cubbyllm.worlds.firm import across, binder, lexicon_mount, nightly
from cubbyllm.worlds.firm.index import FirmIndex
from cubbyllm.worlds.firm.typed import TypedFirm

HAVE_LEXICON = data_dir("lexicon_en_fr.jsonl").exists()


def _mount(tmp_path, files):
    root = tmp_path / "Firm"
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    nightly.run(root, tmp_path / "s.sqlite", lambda *_: None)
    return TypedFirm(FirmIndex(tmp_path / "s.sqlite"))


def test_off_the_lexicon_adds_nothing(monkeypatch):
    monkeypatch.delenv(lexicon_mount.FLAG, raising=False)
    assert lexicon_mount.widen("Supplier", set()) == set()


@pytest.mark.skipif(not HAVE_LEXICON, reason="the WordNet+WOLF lexicon is not on this machine")
def test_a_header_takes_the_other_language_only(monkeypatch):
    monkeypatch.setenv(lexicon_mount.FLAG, "1")
    assert "fournisseur" in lexicon_mount.widen("Supplier", set())
    assert "fairy" not in lexicon_mount.widen("Fee", set())          # the English "fee", never the French "fee"


@pytest.mark.skipif(not HAVE_LEXICON, reason="the WordNet+WOLF lexicon is not on this machine")
def test_a_french_question_binds_an_english_header_and_the_widening_is_counted(tmp_path, monkeypatch):
    monkeypatch.setenv(lexicon_mount.FLAG, "1")
    t = _mount(tmp_path, {"equipment/inventory.csv": "Item,Supplier\nDrone D-1,Acme Aerial\n"})
    assert binder.bind(t, "Le fournisseur du drone D-1 ?")["triple"].obj == "Acme Aerial"
    assert t.widened["headers"] >= 1 and t.widened["words"] >= 1


def test_the_basis_is_the_unit_and_a_different_basis_is_another_fact(tmp_path):
    t = _mount(tmp_path, {"finance/charges.csv": "Charge,Fee (CAD),Basis\nLate fee,40,monthly\nKey deposit,25,\n",
                          "notes/price_list.md": "# Prices\n\nLate fee (per month): $45\n\nKey deposit (per year): $30\n"})
    late = next(r for r in t.rows if r["key"] == "Late fee")
    key = next(r for r in t.rows if r["key"] == "Key deposit")
    got = across.others(t, late, late["cells"][1])
    assert [o["value"] for o in got] == ["$45"]                         # the same basis, read as one unit
    assert across.others(t, key, key["cells"][1]) == []                # fixed against a year: another fact


def test_a_percentage_pairs_only_with_a_percentage(tmp_path):
    t = _mount(tmp_path, {"finance/charges.csv": "Charge,Rate\nLate interest,2%\n",
                          "notes/terms.md": "# Terms\n\nLate interest: 3%\n\nOther: $3\n"})
    row = next(r for r in t.rows if r["key"] == "Late interest")
    assert [o["value"] for o in across.others(t, row, row["cells"][1])] == ["3%"]
