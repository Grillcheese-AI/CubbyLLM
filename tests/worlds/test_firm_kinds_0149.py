"""Order 0149, fix 2: a kind is a kind in both languages. A column concept attaches only where the column's values
have the concept's shape, so an email column never takes the address concept's "location" (made-up tables)."""
from cubbyllm.worlds.firm import binder, concepts, nightly
from cubbyllm.worlds.firm.index import FirmIndex
from cubbyllm.worlds.firm.typed import TypedFirm


def _firm(tmp_path, text):
    root = tmp_path / "Firm"
    (root / "achats").mkdir(parents=True)
    (root / "achats" / "partenaires.csv").write_text(text, encoding="utf-8")
    nightly.run(root, tmp_path / "s.sqlite", lambda *_: None)
    return TypedFirm(FirmIndex(tmp_path / "s.sqlite"))


def test_a_columns_shape_is_read_from_its_values():
    assert concepts.shape_of(["a@b.test", "c@d.test"]) == "email"
    assert concepts.shape_of(["555-0101", "+1 (514) 555-0199"]) == "phone"
    assert concepts.shape_of(["2021-04-12"], ["date"]) == "date"
    assert concepts.shape_of(["12 rue des Pins", "4 Elm St"], ["text", "text"]) == "text"


def test_an_email_column_never_takes_a_place_concept(tmp_path, monkeypatch):
    monkeypatch.setenv(concepts.FLAG, "1")
    t = _firm(tmp_path, "Code,Raison sociale,Adresse électronique,Adresse\n"
                        "P-1,Orme et fils,contact@orme.test,12 rue des Pins\n")
    cells = {c["header"]: c for r in t.rows for c in r["cells"]}
    assert "locat" not in cells["Adresse électronique"]["asks"]
    assert ("locat" in cells["Adresse"]["asks"]) == ("locat" not in concepts._shared())   # a shared ask-word: none
    b = binder.bind(t, "What is the location of P-1?")
    assert not b["bound"] or b["cell"]["value"] == "12 rue des Pins"


def test_with_no_place_column_a_location_question_refuses(tmp_path, monkeypatch):
    monkeypatch.setenv(concepts.FLAG, "1")
    t = _firm(tmp_path, "Code,Raison sociale,Adresse électronique\nP-1,Orme et fils,contact@orme.test\n")
    assert not binder.bind(t, "What is the location of P-1?")["bound"]


def test_an_ask_word_under_two_concepts_widens_to_none(monkeypatch):
    monkeypatch.setenv(concepts.FLAG, "1")
    shared = concepts._shared()
    assert shared and all(not (shared & asks) for _n, _h, asks, _s in concepts.table())
