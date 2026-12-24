"""Order 0147, item 4 (Nick's yes, 2026-12-24): a claim's short name is taken as its one far-ahead item by in-links in
the store (20x the runner-up and 100 of its own), named in full in the reply; otherwise it is asked back."""
from __future__ import annotations

import contextlib

import pytest

from cubbyllm.reasoning import claim_prominent as CP
from cubbyllm.reasoning import claim_turn as CT
from cubbyllm.worlds.base import FactStore

from .test_claim_items_0147 import _ids, _loop  # noqa: F401  (fixtures: the item lookup, the loop)


@pytest.fixture(autouse=True)
def _functional(monkeypatch):
    monkeypatch.setattr(CT, "functional", lambda: frozenset({"capital", "place of birth"}))


def test_the_top_item_is_taken_only_far_ahead_of_the_next():
    assert CP.top({"Q254": 1691, "Q21285811": 29}) == "Q254"          # Mozart, 58x
    assert CP.top({"Q230": 34141, "Q1428": 6204}) is None             # Georgia, 5.5x: asked back
    assert CP.top({"Q1": 99, "Q2": 1}) is None                        # under 100 of its own
    assert CP.top({"Q1": 100}) == "Q1"
    assert CP.top({f"Q{i}": 1000 if i == 0 else 1 for i in range(CP.CANDIDATES_MAX + 1)}) is None


class Store:
    LINKS = {"Q254": 1691, "Q76523": 40, "Q21285811": 29}

    def __call__(self, req):
        if req["op"] == "name":
            return {"hits": [{"id": q, "how": "exact", "kind": 0, "lang": "en"} for q in self.LINKS]}
        if req["op"] == "pointing_at":
            return {"total": self.LINKS.get(req["value"], 0)}
        if req["op"] == "get":
            return {"names": [["en", 0, "Wolfgang Amadeus Mozart"], ["fr", 0, "Wolfgang Amadeus Mozart"]]}
        return {}


def _pick(monkeypatch, store, pins):
    monkeypatch.setenv(CP.FLAG, "1")
    monkeypatch.setattr(CP, "_store", lambda worlds: store)

    @contextlib.contextmanager
    def pinned(s, q):
        pins.append((s, q))
        yield
    return CP.picker([object()], lambda q: (lambda s: pinned(s, q)))


def test_off_there_is_no_picker(monkeypatch):
    monkeypatch.delenv(CP.FLAG, raising=False)
    monkeypatch.setattr(CP, "_store", lambda worlds: Store())
    assert CP.picker([object()], lambda q: None) is None


def test_the_item_taken_must_be_one_of_the_loops_namesakes(monkeypatch):
    pick = _pick(monkeypatch, Store(), [])
    assert pick("Mozart", {"Q254", "Q76523"})[:2] == ("Q254", "Wolfgang Amadeus Mozart")
    assert pick("Mozart", {"Q76523", "Q21285811"}) is None


class Namesakes(FactStore):
    def namesakes(self, name):
        from cubbyllm.reasoning.planner import Triple
        row = lambda who: [("f", Triple(subj=who, rel="occupation", obj="composer"))]   # noqa: E731
        return {"Q254": row("Wolfgang Amadeus Mozart"), "Q76523": row("Leopold Mozart")} if name.lower() == "mozart" else {}


def _verdict(text, pick, answer="Salzburg"):
    from .test_claim_items_0147 import IDS
    IDS["augsburg"] = {"Q2749"}
    ask = _loop(answer, ["Q254"], sorted(_ids(answer)), rel="place of birth", subj="Mozart")
    store = (lambda q, rel: {"Q34713"} if q == "Q254" else {"Q2749"})       # Leopold: born in Augsburg
    return CT.verdict(text, [Namesakes()], ask, ids=_ids, within=lambda q: set(), store_vals=store, pick=pick)


def test_without_the_pick_a_shared_name_is_asked_back():
    assert _verdict("Was Mozart born in Salzburg?", None)["verdict"] == "which"


def test_a_name_taken_answers_pinned_and_names_the_item_in_full(monkeypatch):
    pins = []
    v = _verdict("Was Mozart born in Salzburg?", _pick(monkeypatch, Store(), pins))
    assert v["verdict"] == "yes" and "Wolfgang Amadeus Mozart" in v["reply"]
    assert ("Mozart", "Q254") in pins                                 # the loop's walk ran pinned to the item taken
    v = _verdict("Was Mozart born in Vienna?", _pick(monkeypatch, Store(), []))
    assert v["verdict"] == "no" and "Wolfgang Amadeus Mozart" in v["reply"]


def test_a_namesake_that_holds_x_still_blocks_the_no(monkeypatch):
    v = _verdict("Was Mozart born in Augsburg?", _pick(monkeypatch, Store(), []))
    assert v["verdict"] == "cant_confirm"


def test_the_loop_answering_about_another_item_than_the_one_taken_is_not_a_yes(monkeypatch):
    from .test_claim_items_0147 import IDS
    ask = _loop("Salzburg", ["Q76523"], ["Q34713"], rel="place of birth", subj="Mozart")
    v = CT.verdict("Was Mozart born in Salzburg?", [Namesakes()], ask, ids=_ids, within=lambda q: set(),
                   pick=_pick(monkeypatch, Store(), []))
    assert IDS and v["verdict"] == "cant_confirm" and v["why"] == "other_subject_recorded"


def test_a_namesake_the_asker_chose_runs_the_loops_walk_pinned_to_it():
    inside = []

    @contextlib.contextmanager
    def chose(s):                                        # the board's pin: the asker picked Leopold
        inside.append(True)
        yield
        inside.pop()

    seen = []
    loop = _loop("Augsburg", ["Q76523"], ["Q2749"], rel="place of birth", subj="Mozart")

    def ask(q):
        seen.append(bool(inside))
        return loop(q)
    CT.verdict("Was Mozart born in Augsburg?", [Namesakes()], ask, pin=chose, ids=_ids, within=lambda q: set())
    assert seen and all(seen)
