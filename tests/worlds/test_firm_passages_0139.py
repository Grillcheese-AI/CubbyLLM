"""Order 0139, CB_FIRM_PASSAGES=1: a passage answers again only when it covers the question's predicate and holds one
new span of the asked type, the places agree and the sentence is read again. On a firm written for this, never a
round's rows."""
import pytest

from cubbyllm.worlds.firm import nightly
from cubbyllm.worlds.firm.answer import answer
from cubbyllm.worlds.firm.index import FirmIndex


@pytest.fixture()
def idx(tmp_path):
    root = tmp_path / "Harbourline"
    (root / "procedures").mkdir(parents=True)
    (root / "procedures" / "site_rules.md").write_text(
        "# Site rules\n\nHelmets are required within 12 metres of the crane.\n\n"
        "Gifts: staff may accept gifts from suppliers worth at most 50 dollars.\n\n"
        "The gate opens at 7 am and the yard closes between 4 pm and 6 pm.\n", encoding="utf-8")
    store = tmp_path / "store.sqlite"
    nightly.run(root, store, lambda *_: None)
    i = FirmIndex(store)
    yield i
    i.close()


def test_off_no_passage_answers(idx, monkeypatch):
    monkeypatch.delenv("CB_FIRM_PASSAGES", raising=False)
    assert answer(idx, "Within what distance of the crane are helmets required?")["kind"] == "dont_know"


def test_on_a_passage_covering_the_question_with_one_span_answers_quoted_with_its_place(idx, monkeypatch):
    monkeypatch.setenv("CB_FIRM_PASSAGES", "1")
    r = answer(idx, "Within what distance of the crane are helmets required?")
    assert r["kind"] == "answer" and "12 metres" in r["reply"] and "site_rules.md" in r["reply"]


def test_on_a_sentence_on_the_topic_that_lacks_the_questions_verb_refuses(idx, monkeypatch):
    monkeypatch.setenv("CB_FIRM_PASSAGES", "1")                         # F002's kind: on topic, no "declared", no who
    r = answer(idx, "To whom must a gift worth more than 50 dollars be declared?")
    assert r["kind"] == "dont_know"


def test_on_a_sentence_with_two_spans_of_the_asked_type_refuses(idx, monkeypatch):
    monkeypatch.setenv("CB_FIRM_PASSAGES", "1")
    r = answer(idx, "At what time does the yard close?")                # "between 4 pm and 6 pm": two times
    assert r["kind"] == "dont_know"


def test_on_a_fact_answers_before_any_passage():
    from cubbyllm.worlds.firm import passages
    fact = {"kind": "fact", "text": "Rate: 92"}
    psg = {"kind": "passage", "text": "The rate is 95 dollars.", "span": "95 dollars"}
    assert passages.agree([psg, fact]) == [fact]                        # r3-166, r3-174: no passage beside a fact
    assert passages.agree([psg]) == [psg]
