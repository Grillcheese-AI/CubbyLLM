"""Order 0147, items 1-3: the loop records the items of the facts it hands out (CB_FACT_ITEMS), and the claim check
reads them: the value matched by item, never by spelling; a subject the claim can't name gives "can't confirm"."""
from __future__ import annotations

import types

import pytest

from cubbyllm.reasoning import claim_turn as CT
from cubbyllm.reasoning import fact_items as FI
from cubbyllm.worlds.base import FactStore
from cubbyllm.reasoning.planner import Triple

IDS = {"yerevan": {"Q1953"}, "erevan": {"Q1953"}, "armenia": {"Q399"}, "gyumri": {"Q181930"},
       "mozart": {"Q254", "Q76523"}, "salzburg": {"Q34713"}, "vienna": {"Q1741"}, "leopold mozart": {"Q76523"}}


def _ids(text):
    from cubbyllm.reasoning.planner import normalize
    return set(IDS.get(normalize(text), set()))


@pytest.fixture(autouse=True)
def _functional(monkeypatch):
    monkeypatch.setattr(CT, "functional", lambda: frozenset({"capital", "place of birth"}))


def _loop(answer, subj_items, value_items, values=None, rel="capital", subj="Armenia"):
    def ask(q):
        fact = f"{answer} is the {rel} of {subj}"
        hold = values or [answer]
        return {"answer": answer, "verified": True, "tier": None, "reply": f"{answer}.", "reason": None,
                "hop_values": hold, "trace": [fact],
                "fact_items": [{"fact": fact, "subject": subj_items, "rel": rel, "value": value_items, "world": "wdstore"}],
                "value_items": [{"label": v, "value": value_items if v == answer else sorted(_ids(v))} for v in hold]}
    return ask


def _v(text, ask):
    return CT.verdict(text, [FactStore()], ask, ids=_ids, within=lambda q: set())


def test_off_the_record_is_unchanged(monkeypatch):
    monkeypatch.delenv(FI.FLAG, raising=False)
    assert FI.record(types.SimpleNamespace(result=None), object()) == {}


def test_the_record_names_each_hops_subject_relation_value_and_world(monkeypatch):
    monkeypatch.setenv(FI.FLAG, "1")
    w = types.SimpleNamespace(name="wdstore", statements_of=lambda s, r, o: [
        {"item": "Q399", "value": {"entity": "Q1953" if o == "Yerevan" else "Q181930"}}])
    hop = types.SimpleNamespace(triple=Triple(subj="Armenia", rel="capital", obj="Yerevan"),
                                fact="Yerevan is the capital of Armenia", values=("Yerevan", "Gyumri"))
    got = FI.record(types.SimpleNamespace(result=types.SimpleNamespace(trace=[hop])), w)
    assert got["fact_items"] == [{"fact": "Yerevan is the capital of Armenia", "subject": ["Q399"], "rel": "capital",
                                  "value": ["Q1953"], "world": "wdstore"}]
    assert [e["value"] for e in got["value_items"]] == [["Q1953"], ["Q181930"]]


def test_a_world_that_recorded_nothing_gives_empty_lists_never_a_guess(monkeypatch):
    monkeypatch.setenv(FI.FLAG, "1")
    assert FI.items([object()], "A", "r", "B", "B is the r of A") == {
        "fact": "B is the r of A", "subject": [], "rel": "r", "value": [], "world": None}


def test_the_value_is_matched_by_item_across_spellings():
    v = _v("Is Erevan the capital of Armenia?", _loop("Yerevan", ["Q399"], ["Q1953"]))
    assert v["verdict"] == "yes"


def test_with_the_record_a_value_of_no_item_is_never_a_yes_by_its_words():
    v = _v("Is Yerevan the capital of Armenia?", _loop("Yerevan", ["Q399"], []))
    assert v["verdict"] == "cant_confirm" and v["why"] == "value_unresolved"


def test_a_subject_the_claim_cant_name_gives_cant_confirm_never_no():
    v = _v("Was Mozart born in Vienna?", _loop("Augsburg", ["Q9999"], ["Q2749"], rel="place of birth", subj="Mozart"))
    assert v["verdict"] == "cant_confirm" and v["why"] == "other_subject_recorded"


def test_the_loops_subject_among_the_names_items_lets_the_no_stand():
    IDS["augsburg"] = {"Q2749"}
    v = _v("Is Vienna the place of birth of Leopold Mozart?",
           _loop("Augsburg", ["Q76523"], ["Q2749"], rel="place of birth", subj="Leopold Mozart"))
    assert v["verdict"] == "no"


@pytest.mark.parametrize("tier", ["at_one_point", "ended", "event", "reported", "a_tier_added_later"])
def test_a_present_claim_in_a_tier_not_known_as_now_is_never_a_yes(tier):
    ask = _loop("Yerevan", ["Q399"], ["Q1953"])
    v = _v("Is Yerevan the capital of Armenia?", lambda q: {**ask(q), "tier": tier})
    assert v["verdict"] == "cant_confirm" and v["why"] == "changes_undated"


def test_a_present_claim_in_a_known_now_tier_stays_a_yes():
    ask = _loop("Yerevan", ["Q399"], ["Q1953"])
    assert _v("Is Yerevan the capital of Armenia?", lambda q: {**ask(q), "tier": None})["verdict"] == "yes"


def _no_case(store):
    IDS["augsburg"] = {"Q2749"}
    IDS["mozart"] = {"Q254", "Q76523"}
    ask = _loop("Salzburg", ["Q254"], ["Q34713"], rel="place of birth", subj="Mozart")
    return CT.verdict("Was Mozart born in Augsburg?", [FactStore()], ask, ids=_ids, within=lambda q: set(),
                      store_vals=store)


def test_a_no_stands_only_when_no_other_item_of_the_name_holds_x():
    assert _no_case(lambda q, rel: {"Q34713"} if q == "Q254" else {"Q9"})["verdict"] == "no"
    v = _no_case(lambda q, rel: {"Q2749"} if q == "Q76523" else {"Q34713"})   # Leopold Mozart: born in Augsburg
    assert v["verdict"] == "cant_confirm" and v["why"] == "namesake_holds_x"


def test_past_the_cap_of_namesakes_there_is_no_no(monkeypatch):
    from cubbyllm.reasoning import claim_items as CI
    monkeypatch.setattr(CI, "NAMESAKES_MAX", 0)
    assert _no_case(lambda q, rel: set())["why"] == "namesakes_too_many"
