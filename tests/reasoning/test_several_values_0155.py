"""Order 0155's item 2d through the ask loop: under CB_PLACE_SUBJECT=1, CB_PLACE_RELATION=1 and CB_STATEMENT_TIME=1,
a placed question read by id whose property holds several standing values at the best rank says them all, in the
source's order; a property whose constraint holds one value (or can't be read) keeps today's refusal, unless the item
is one of the constraint's exceptions or each statement carries a separator that is not a time (single value and single
best value alike); the rank is read first. Any flag off: today's refusal."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import several_values as S  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from test_id_read_0157 import Live  # noqa: E402
from test_restate_place_0155 import Q, ask  # noqa: E402

FLAGS = ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION", "CB_STATEMENT_TIME")


def st(qid, rank="normal", quals=None):
    return {"rank": rank, "mainsnak": {"datavalue": {"type": "wikibase-entityid", "value": {"id": qid}}},
            "qualifiers": quals or {}}


def single(*exceptions, separators=()):
    q = {"P2303": [{"datavalue": {"value": {"id": x}}} for x in exceptions],
         "P4155": [{"datavalue": {"value": {"id": x}}} for x in separators]}
    return {"P2302": [st("Q19474404", quals=q)]}


class Dated(Live):
    """The live source with its ranks beside its facts, as `WikidataSource.facts` keeps them under CB_STATEMENT_TIME."""

    def __init__(self, claims, ranks):
        names = {"Q10": "owendo", "Q11": "libreville"}
        facts = [f"{names[q]} is the capital of gabon" for q in ranks]
        super().__init__(claims, {"gabon": facts})
        self.ranks = dict(zip(facts, ranks.values()))

    def facts(self, entity, relations=None, via=None):
        out = super().facts(entity, relations, via)
        self.times = {f: {"rank": r} for f, r in self.ranks.items()}
        return out


def two(prop=None, ranks=None, quals=None):
    ranks = ranks or {"Q10": "normal", "Q11": "normal"}
    claims = {"Q2": {"P36": [st(q, r, quals) for q, r in ranks.items()]}}
    if prop is not None:
        claims["P36"] = prop
    return Dated(claims, ranks)


def test_a_property_holding_several_says_every_standing_value_in_the_sources_order(monkeypatch):
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two(prop={"P31": [st("Q18616576")]}))
    assert rec["id_read"]["statements"] == 2 and rec["verified"], rec
    assert normalize(rec["answer"]) == "owendo and libreville"          # the source's order, not the labels'


def test_a_constraint_that_cant_be_read_is_a_conflict(monkeypatch):
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two())
    assert rec["answer"] is None and rec["reason"] == "ambiguous_hop", rec


def test_single_value_holds_one_unless_the_item_is_an_exception(monkeypatch):
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two(prop=single("Q99")))
    assert rec["answer"] is None and rec["reason"] == "ambiguous_hop"
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two(prop=single("Q2")))
    assert rec["verified"] and normalize(rec["answer"]) == "owendo and libreville", rec


def test_a_separator_parts_them_but_a_time_does_not(monkeypatch):
    by = {"P459": [{"datavalue": {"value": {"id": "Q1"}}}]}
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two(prop=single(separators=("P459", "P580")), quals=by))
    assert rec["verified"] and normalize(rec["answer"]) == "owendo and libreville", rec
    start = {"P580": [{"datavalue": {"value": {"time": "+1960-08-17T00:00:00Z"}}}]}
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two(prop=single(separators=("P580",)), quals=start))
    assert rec["answer"] is None and rec["reason"] == "ambiguous_hop", rec


def test_the_rank_is_read_first(monkeypatch):
    rec, _ = ask(Q, monkeypatch, flags=FLAGS, src=two(prop={}, ranks={"Q10": "normal", "Q11": "preferred"}))
    assert rec["verified"] and normalize(rec["answer"]) == "libreville", rec


def test_off_the_refusal_is_todays(monkeypatch):
    rec, _ = ask(Q, monkeypatch, flags=FLAGS[:2], src=two(prop={"P31": [st("Q18616576")]}))
    assert rec["answer"] is None and rec["reason"] == "ambiguous_hop", rec
    assert S.HOLDS.get() is None


def test_single_best_value_is_read_as_single_value_after_the_rank():
    c = {"kind": "single best value", "exceptions": ["Q2"], "separators": ["P459"]}
    assert S.verdict(c, "Q2", [st("Q10"), st("Q11")]) == "several"                # an exception
    assert S.verdict(c, "Q3", [st("Q10"), st("Q11")]) == "one"                     # a conflict
    by = {"P459": [{"datavalue": {"value": {"id": "Q1"}}}]}
    assert S.verdict(c, "Q3", [st("Q10", quals=by), st("Q11", quals=by)]) == "several"
    assert S.verdict(None, "Q2", [st("Q10"), st("Q11")]) == "one"
    assert S.verdict({"kind": None, "exceptions": [], "separators": []}, "Q2", []) == "several"
