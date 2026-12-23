"""Order 0139, CB_FIRM_GLOSSARY=1: the general office glossary widens what a question's words match (EN and FR, both
ways; framing words to header concepts), and never answers by itself. On a firm written for this, never a round's rows."""
import pytest

from cubbyllm.worlds.firm import nightly, words as W
from cubbyllm.worlds.firm.answer import answer
from cubbyllm.worlds.firm.index import FirmIndex


@pytest.fixture()
def idx(tmp_path):
    root = tmp_path / "Ridgeway"
    (root / "projects").mkdir(parents=True)
    (root / "projects" / "register.csv").write_text(
        "Project,Title,Status,Fee (CAD)\nR-11,Canal bank survey,In progress,4200\nR-12,Mill road staking,Complete,1800\n",
        encoding="utf-8")
    store = tmp_path / "store.sqlite"
    nightly.run(root, store, lambda *_: None)
    i = FirmIndex(store)
    yield i
    i.close()


def test_off_nothing_changes(monkeypatch):
    monkeypatch.delenv("CB_FIRM_GLOSSARY", raising=False)
    assert W.stem("status") not in W.alts(W.fold("état"))


def test_on_the_groups_join_both_languages_and_framing_words(monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    assert W.stem("status") in W.alts(W.fold("état")) and W.stem("status") in W.alts("stand")
    assert W.stem("fee") in W.alts(W.fold("coûte")) and W.stem("fee") in W.alts("worth")


def test_on_a_french_question_on_english_headers_answers(idx, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    r = answer(idx, "Quel est l'état du projet R-11 ?", "fr")
    assert r["kind"] == "answer" and "In progress" in r["reply"]
    monkeypatch.delenv("CB_FIRM_GLOSSARY")
    assert answer(idx, "Quel est l'état du projet R-11 ?", "fr")["kind"] == "dont_know"


def test_on_an_absent_question_still_refuses(idx, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    assert answer(idx, "What is the status of project R-99?")["kind"] == "dont_know"
    assert answer(idx, "Who is the client's dentist?")["kind"] == "dont_know"
