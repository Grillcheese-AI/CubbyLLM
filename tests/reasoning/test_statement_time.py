"""Order 0152 (CB_STATEMENT_TIME=1): what is current and what has ended, on the statements' own dates."""
from types import SimpleNamespace as NS

import pytest

from cubbyllm.reasoning import statement_time as st
from cubbyllm.reasoning.planner import Triple
from cubbyllm.reasoning.question_forms import tense_of
from cubbyllm.sources.wikidata import WikidataSource


def _ts(t):
    return {"datavalue": {"value": {"time": t}}}


def _st(qid, rank="normal", start=None, end=None, end_unknown=False):
    q = {}
    if start:
        q["P580"] = [_ts(start)]
    if end:
        q["P582"] = [_ts(end)]
    if end_unknown:
        q["P582"] = [{"snaktype": "somevalue"}]
    return {"rank": rank, "qualifiers": q,
            "mainsnak": {"datatype": "wikibase-item", "datavalue": {"type": "wikibase-entityid", "value": {"id": qid}}}}


VENICE = {"P38": [_st("Q1", end="+1797-05-12T00:00:00Z")], "P37": [_st("Q2")],
          "P576": [{"rank": "normal", "mainsnak": _ts("+1797-05-12T00:00:00Z")}]}
BELARUS = {"P38": [_st("Q10", start="+2000-00-00T00:00:00Z", end="+2016-00-00T00:00:00Z"),
                   _st("Q11", rank="preferred", start="+2016-00-00T00:00:00Z"),
                   _st("Q12", start="+1992-00-00T00:00:00Z", end="+2000-00-00T00:00:00Z")]}
LABELS = {"P38": "currency", "P37": "official language", "P576": "dissolved, abolished or demolished date",
          "Q1": "Venetian lira", "Q2": "Venetian", "Q10": "Belarusian ruble", "Q11": "Belarusian ruble",
          "Q12": "Belarusian ruble"}


def _source(monkeypatch, claims, label):
    src = WikidataSource(cache_dir=None, offline=True)
    monkeypatch.setattr(src, "resolve", lambda *a, **k: ("Q0", label))
    monkeypatch.setattr(src, "_claims", lambda qid: claims)
    monkeypatch.setattr(src, "_labels_for", lambda ids: {i: LABELS[i] for i in ids if i in LABELS})
    monkeypatch.setattr(src, "_save_links", lambda: None)
    return src


@pytest.fixture
def flag(monkeypatch):
    monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    yield
    st.ASKED_NOW.set(False)


def test_off_source_keeps_only_the_time_qualifiers(monkeypatch):
    monkeypatch.delenv("CB_STATEMENT_TIME", raising=False)
    src = _source(monkeypatch, VENICE, "Republic of Venice")
    src.facts("Republic of Venice")
    assert src.times == {"venetian lira is the currency of republic of venice": {"end": "1797-05-12"}}
    assert tense_of("Quelle est la monnaie de république de Venise ?") is None


def test_on_rank_and_the_items_end_beside_every_fact(monkeypatch, flag):
    src = _source(monkeypatch, VENICE, "Republic of Venice")
    src.facts("Republic of Venice")
    assert src.times["venetian lira is the currency of republic of venice"] == {"end": "1797-05-12", "rank": "normal"}
    lang = src.times["venetian is the official language of republic of venice"]
    assert lang == {"rank": "normal", "end": "1797-05-12", "ended_with": "item"}     # the state ended, its statement did not say
    assert st.ended(lang) and not st.standing(lang)


def test_one_text_several_statements_the_standing_one_keeps_it(monkeypatch, flag):
    src = _source(monkeypatch, BELARUS, "Belarus")
    src.facts("Belarus")
    w = src.times["belarusian ruble is the currency of belarus"]
    assert w == {"start": "2016-00-00", "rank": "preferred"} and st.standing(w)


def test_item_end_unknown_and_absent():
    assert st.item_end({"P576": [{"rank": "normal", "mainsnak": {"snaktype": "somevalue"}}]}) == "?"
    assert st.item_end({"P576": [{"rank": "deprecated", "mainsnak": _ts("+1900-01-01T00:00:00Z")}]}) is None
    assert st.item_end({"P582": [{"rank": "normal", "mainsnak": _ts("-0044-03-15T00:00:00Z")}]}) == "-0044-03-15"
    assert st.read(_st("Q1", end_unknown=True), {}, None) == {"rank": "normal", "end": "?"}


def test_ended_against_today():
    assert st.ended({"end": "1797-00-00"}) and st.ended({"end": "?"}) and st.ended({"end": "-0044-03-15"})
    assert not st.ended({"end": "2999-01-01"}) and not st.ended({}) and not st.ended({"rank": "normal"})


def _cands(*objs):
    return [(f"{o} is the capital of X", Triple(obj=o, rel="capital", subj="X")) for o in objs]


def test_pick_current_at_the_best_rank(flag):
    st.ASKED_NOW.set(True)
    times = {"warsaw is the capital of x": {"rank": "normal"}, "kraków is the capital of x": {"rank": "normal", "end": "1596"},
             "gniezno is the capital of x": {"rank": "normal", "end": "1038"}}
    assert st.pick(_cands("Warsaw", "Kraków", "Gniezno"), times)[1].obj == "Warsaw"
    times = {"swedish is the capital of x": {"rank": "preferred"}, "sámi is the capital of x": {"rank": "normal"}}
    assert st.pick(_cands("Swedish", "Sámi"), times)[1].obj == "Swedish"
    times = {"a is the capital of x": {"rank": "normal"}, "b is the capital of x": {"rank": "normal"}}
    assert st.pick(_cands("A", "B"), times) is None                         # two current values: not one


def test_pick_all_ended_the_last_one_and_only_from_statements(flag):
    st.ASKED_NOW.set(True)
    times = {"venice is the capital of x": {"rank": "normal", "start": "0810", "end": "1797"},
             "malamocco is the capital of x": {"rank": "normal", "start": "0742", "end": "0810"}}
    assert st.pick(_cands("Venice", "Malamocco"), times)[1].obj == "Venice"
    assert st.pick(_cands("Venice", "Other"), dict(times, **{"other is the capital of x": {}})) is None   # one unread
    st.ASKED_NOW.set(False)
    assert st.pick(_cands("Venice", "Malamocco"), times) is None             # asked about the past: not this rule


def test_french_tense_when_on(flag):
    assert tense_of("Quelle est la monnaie de république de Venise ?") == "present"
    assert tense_of("Quelle était la capitale de Venise ?") == "past"
    assert tense_of("Quelle a été la capitale de Venise ?") == "past"
    assert tense_of("Quelle sera la capitale ?") == "future"
    assert tense_of("What was the capital of Venice?") == "past"             # English first, as before


def _loop_lr(when, answer="Venetian lira"):
    fact = "Venetian lira is the currency of Republic of Venice"
    h = NS(fact=fact, triple=Triple(obj=answer, rel="currency", subj="Republic of Venice"))
    loop = NS(world=NS(times={fact.lower(): when}), contested=set())
    return loop, NS(result=NS(trace=[h], answer=answer))


def test_say_ended_in_the_past_with_its_end(flag):
    loop, lr = _loop_lr({"rank": "normal", "end": "1797-05-12"})
    rec = {"answer": "Venetian lira", "verified": True}
    assert st.say_ended(loop, "What is the currency of Republic of Venice?", lr, rec)
    assert rec["tier"] == "ended" and rec["reply"] == "Venetian lira was the currency of Republic of Venice until 1797."
    rec = {"answer": "Venetian lira", "verified": True}
    assert st.say_ended(loop, "Quelle est la monnaie de Republic of Venice ?", lr, rec)
    assert rec["reply"] == "Venetian lira a été currency de Republic of Venice jusqu'en 1797."
    rec = {"answer": "Venetian lira", "verified": True}
    assert not st.say_ended(loop, "What was the currency of Republic of Venice?", lr, rec) and "tier" not in rec


def test_say_ended_unknown_end_asks_which_time(flag):
    loop, lr = _loop_lr({"rank": "normal", "end": "?"})
    rec = {"answer": "Venetian lira", "verified": True}
    assert st.say_ended(loop, "What is the currency of Republic of Venice?", lr, rec)
    assert rec["answer"] is None and not rec["verified"] and rec["reason"] == "ended_undated" and rec["clarify"]


def test_say_ended_leaves_current_and_off_alone(monkeypatch, flag):
    loop, lr = _loop_lr({"rank": "normal"})
    assert not st.say_ended(loop, "What is the currency of Republic of Venice?", lr, {"answer": "x"})
    monkeypatch.delenv("CB_STATEMENT_TIME")
    loop, lr = _loop_lr({"rank": "normal", "end": "1797"})
    assert not st.say_ended(loop, "What is the currency of Republic of Venice?", lr, {"answer": "x"})
