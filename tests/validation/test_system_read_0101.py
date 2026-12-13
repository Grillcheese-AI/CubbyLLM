"""Order 0101's read, pinned on fixtures (no store, no model, no network).

Pinned: the sample is the n smallest SHA-256 of ``0101:<set>:<question id>`` (stable, set-salted); Mintaka's golds in
each language (an item's label there and in English; yes / no in the language); the store adapter's values as the
API's datavalues (a time takes its node's precision and a sign); the ceiling's two hops (forward then forward; back
then forward, for an item gold the subjects pointing at both; a number reached is recorded and never the class; class
links never a hop); what a plan expresses (one hop less a qualifier-only gold, two hops forward only); the funnel's
steps; the regression's lead; wrong among spoken counts a debatable read as wrong and lists the unread; the cost's
refusal rate for a target.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from fact_store.audit_store import datavalue  # noqa: E402
from system_eval import ceiling_0101 as C  # noqa: E402
from system_eval import ceiling_read_0101 as CR  # noqa: E402
from system_eval import cost_0101 as K  # noqa: E402
from system_eval import read_0101 as R  # noqa: E402
from system_eval import sample_0101 as S  # noqa: E402
from system_eval.bench import mintaka_golds  # noqa: E402


def test_the_sample_is_the_smallest_hashes_and_salted_by_set():
    rows = [{"id": f"nq:{i}"} for i in range(50)]
    got = S.pick(rows, "nq", 5)
    assert got == S.pick(list(reversed(rows)), "nq", 5)                 # the order of the rows does not matter
    assert got == sorted(got, key=lambda i: S.key("nq", S.qid(i)))[:5]
    assert max(S.key("nq", S.qid(i)) for i in got) < min(S.key("nq", S.qid(r["id"])) for r in rows if r["id"] not in got)
    assert S.pick([{"id": f"webq:{i}"} for i in range(50)], "webq", 5) != [g.replace("nq", "webq") for g in got]
    assert S.qid("mintaka:e75c4a1d") == "e75c4a1d"


def test_mintaka_golds_in_each_language():
    ent = {"answerType": "entity", "mention": "Paris", "answer": [{"label": {"en": "Paris", "fr": "Paris (ville)"}}]}
    assert mintaka_golds(ent, "fr") == ["Paris (ville)", "Paris"] and mintaka_golds(ent, "en") == ["Paris"]
    yes = {"answerType": "boolean", "mention": None, "answer": [True]}
    assert mintaka_golds(yes, "fr") == ["oui", "True"] and mintaka_golds(yes, "en") == ["yes", "True"]
    assert mintaka_golds({"answerType": "numerical", "mention": "3", "answer": [3]}, "fr") == ["3"]


def test_store_values_become_datavalues():
    node = {"wikibase:timeValue": "1972-12-14T00:00:00Z", "wikibase:timePrecision": "11"}
    assert datavalue({"typed": ["1972-12-14T00:00:00Z", "xsd:dateTime"]}, node) == \
        {"type": "time", "value": {"time": "+1972-12-14T00:00:00Z", "precision": 11}}
    assert datavalue({"typed": ["1972", "xsd:dateTime"]}, None) is None            # no precision: not a value
    assert datavalue({"typed": ["4.10", "xsd:decimal"]}, None)["value"]["amount"] == "4.10"
    assert datavalue({"entity": "Q90"}, None) == {"type": "wikibase-entityid", "value": {"id": "Q90"}}
    assert datavalue({"mono": ["Paris", "fr"]}, None)["value"] == {"text": "Paris", "language": "fr"}


def _st(pid, qid=None, amount=None, rank="normal"):
    dv = {"type": "wikibase-entityid", "value": {"id": qid}} if qid else {"type": "quantity", "value": {"amount": amount}}
    return {pid: [{"mainsnak": {"snaktype": "value", "datavalue": dv}, "rank": rank}]}


class FakeStore:
    def __init__(self, ents, back=None):
        self.ents, self.back = ents, back or {}

    def entities(self, qids, props="claims", langs=""):
        return {q: self.ents[q] for q in qids if q in self.ents}

    def pointing_at(self, qid, limit=1000):
        hits = self.back.get(qid, [])
        return hits[:limit], len(hits)


def test_two_hops_forward_then_forward_and_class_links_are_never_a_hop():
    ents = {"Q1": {"claims": {**_st("P57", "Q2"), **_st("P31", "Q9")}}, "Q2": {"claims": _st("P19", "Q3")},
            "Q9": {"claims": _st("P17", "Q3")}}
    th = C.two_hops(FakeStore(ents), ["Q1"], [{"qids": ["Q3"], "text": ""}], ["Q3"])
    assert th["kind"] == "ff" and th["n_paths"] == 1 and th["paths"][0]["first"]["pid"] == "P57"   # not through P31


def test_two_hops_back_then_forward_for_an_item_gold():
    back = {"Q1": [{"pid": "P161", "subj": "Q5", "rank": "normal"}],
            "Q3": [{"pid": "P57", "subj": "Q5", "rank": "normal"}, {"pid": "P57", "subj": "Q6", "rank": "normal"}]}
    th = C.two_hops(FakeStore({"Q1": {"claims": {}}}, back), ["Q1"], [{"qids": ["Q3"], "text": ""}], ["Q3"])
    assert th["kind"] == "bf" and th["n_paths"] == 1 and th["paths"][0]["first"]["item"] == "Q5"
    assert C.two_hops(FakeStore({"Q1": {"claims": {}}}, back), ["Q1"], [{"qids": ["Q3"], "text": ""}], ["Q3"],
                      back=False)["kind"] is None                                  # the one-hour rule: forward only


def test_a_number_two_hops_away_is_recorded_never_the_class():
    ents = {"Q1": {"claims": _st("P22", "Q2")}, "Q2": {"claims": _st("P1971", amount="+4")}}
    th = C.two_hops(FakeStore(ents), ["Q1"], [{"qids": [], "text": "4"}], [], back=False)
    assert th["kind"] is None and th["number_paths"] == 1


def test_what_a_plan_expresses():
    exp = ("on_item", "two_hops_ff")
    assert CR.expressed({"class": "on_item"}, exp) and not CR.expressed({"class": "on_item", "qualifier_only": True}, exp)
    assert CR.expressed({"class": "two_hops", "two_hops": {"kind": "ff"}}, exp)
    assert not CR.expressed({"class": "two_hops", "two_hops": {"kind": "bf"}}, exp)
    assert not CR.expressed({"class": "on_item_rev"}, exp) and not CR.expressed({"class": "not_found"}, exp)


def test_the_funnel_steps():
    assert R.step({"spoken": True, "reason": None}) == "spoken"
    assert R.step({"spoken": False, "reason": "plan_does_not_cover_question: x"}) == "no_plan"
    assert R.step({"spoken": False, "reason": "unknown_relation"}) == "host_refused"
    assert R.step({"spoken": False, "reason": "entity_unresolved"}) == "walk_failed"
    assert R.step({"spoken": False, "reason": "retrieval_exhausted"}) == "fact_missing"
    assert R.step({"spoken": False, "reason": "ambiguous_entity"}) == "namesake_asked"
    assert R.step({"spoken": False, "reason": "profile"}) == "other"
    assert R.step({"spoken": False, "reason": "something_new"}) == "other:something_new"     # listed, not hidden


def test_the_regression_names_what_differs_upstream():
    old = {"a": {"spoken": False, "verdict": "refused", "answer": None, "refusal": "no_plan", "prompt": "p", "plan": None},
           "b": {"spoken": False, "verdict": "refused", "answer": None, "refusal": "x", "prompt": "q", "plan": ["r"]}}
    new = {"a": {**old["a"], "question": "qa", "refusal": "walk_failed", "prompt": "p2"},
           "b": {**old["b"], "question": "qb"}}
    g = R.regression(old, new)
    assert (g["same"], g["differ"]) == (1, 1) and g["rows"][0]["lead"] == "prompt"


def test_wrong_among_spoken_counts_a_debatable_read_as_wrong():
    recs = {"1": {"id": "1", "spoken": True, "verdict": "right", "question": "q1"},
            "2": {"id": "2", "spoken": True, "verdict": "unmatched", "question": "Q two?", "answer": "x"},
            "3": {"id": "3", "spoken": True, "verdict": "unmatched", "question": "q3", "answer": "y"},
            "4": {"id": "4", "spoken": False, "verdict": "refused", "question": "q4"}}
    got = R.wrong_of_spoken(recs, "webq", {("webq", "q two", "x"): "debatable"})
    assert (got["spoken"], got["matched"], got["wrong"], got["unread"]) == (3, 1, 1, 1)
    assert got["wrong_ids"] == ["2"] and got["to_read"][0]["id"] == "3" and got["line_1pct"] == "not met"


def test_the_refusal_rate_a_target_needs():
    assert K.needed(0.001, 0.0, 10) == 0.099 and K.needed(0.02, 0.0, 100) is None
    assert K.needed(0.0, 0.005, 100) == 0.005


def test_the_swap_preflight_and_the_moved_ids():
    from system_eval import swap_0101 as W
    good = 'create frame: number;\n bind frame, SEED, "$E1";\n bind frame, HOP1, "place of birth";'
    ps = [{"prompt": f"p{i}"} for i in range(4)]
    today = {f"p{i}": good for i in range(4)}
    assert W.preflight(ps, today, {"p0": good, "p1": "garbage"})["verdict"] == "the pairing does not hold"   # 1 < 4 / 2
    assert W.preflight(ps, today, {"p0": good, "p1": good})["verdict"].startswith("the pairing holds")
    a = {("webq", "1"): {"spoken": False, "reason": "no_plan"}, ("webq", "2"): {"spoken": True}}
    b = {("webq", "1"): {"spoken": False, "reason": "unknown_relation"}, ("webq", "2"): {"spoken": False, "reason": "no_plan"}}
    m = W.moved(a, b)["webq"]
    assert m["to_plan"] == ["1"] and m["to_no_plan"] == ["2"]


def test_a_kind_or_place_link_is_never_the_first_hop():
    from fact_store.audit import KIND_OR_PLACE
    assert C.FIRST_NOT >= KIND_OR_PLACE and {"P150", "P2670"} <= C.FIRST_NOT
    ents = {"Q1": {"claims": _st("P17", "Q30")}, "Q30": {"claims": _st("P150", "Q3")}}     # in a country that contains it
    th = C.two_hops(FakeStore(ents), ["Q1"], [{"qids": ["Q3"], "text": ""}], ["Q3"], back=False)
    assert th["kind"] is None and th["place_paths"] == 1
    assert not CR.reached({"class": "on_item", "gold_named": True}) and CR.reached({"class": "on_item_rev"})


def test_a_hub_read_back_and_a_property_page_are_never_the_middle():
    back = {"Q1393": [{"pid": "P150", "subj": "Q30", "rank": "normal"}],              # the U.S. contains Delaware
            "Q6279": [{"pid": "P6", "subj": "Q30", "rank": "normal"}]}
    th = C.two_hops(FakeStore({"Q1393": {"claims": {}}}, back), ["Q1393"], [{"qids": ["Q6279"], "text": ""}], ["Q6279"])
    assert th["kind"] is None
    back = {"Q1": [{"pid": "P1629", "subj": "P9184", "rank": "normal"}], "Q3": [{"pid": "P1855", "subj": "P9184", "rank": "normal"}]}
    assert C.two_hops(FakeStore({"Q1": {"claims": {}}}, back), ["Q1"], [{"qids": ["Q3"], "text": ""}], ["Q3"])["kind"] is None


def test_a_quantity_keeps_its_unit():
    pct = {"wikibase:quantityUnit": "wd:Q11229"}
    assert datavalue({"typed": ["+7", "xsd:decimal"]}, pct)["value"]["unit"] == C.PERCENT
    assert datavalue({"typed": ["+435", "xsd:decimal"]}, {"wikibase:quantityUnit": "wd:Q199"})["value"]["unit"] == "1"
    assert C.SHARE.search("What is the unemployment rate of Brazil?") and not C.SHARE.search("How many Constitutions?")


def test_a_count_is_never_reached_by_a_quantity_with_a_unit():
    years = {"unit": "http://www.wikidata.org/entity/Q24564698"}
    q = "How many Constitutions have been enacted in Brazil?"
    assert C.unit_mismatch([{**years}, {"unit": C.PERCENT}], q)
    assert not C.unit_mismatch([years, {"unit": "1"}], q)                       # one count among them: reached
    assert not C.unit_mismatch([years], "How many years did the war last?")    # the unit is asked
    assert C.unit_mismatch([{"unit": C.PERCENT}], "What is Brazil's population?") and not C.unit_mismatch([{"unit": C.PERCENT}], "What is the unemployment rate?")
    assert not C.unit_mismatch([{"item": "Q1"}], q)                             # not a quantity: never this rule


def test_a_gold_the_set_left_empty_is_not_yes_or_no():
    from fact_store.audit import classify as audit_classify

    class NoStore:
        def entities(self, qids, props="claims", langs="en|fr|mul"):
            return {}

    row = {"id": "mintaka:x", "set": "mintaka", "extra": {"complexity": "multihop"}, "golds": [], "asked": ["Q1"],
           "question": "Who is the adoptive brother of the hero?", "lang": "en"}
    assert audit_classify(NoStore(), row)["class"] == "not_found"
    yes = {**row, "golds": [{"qids": [], "text": "Yes"}]}
    assert audit_classify(NoStore(), yes)["class"] == "not_a_value"


def test_a_namesake_list_read_asked_back_leaves_spoken():
    from system_eval import read_0101 as R
    q = "where did emperor constantine die?"
    recs = {"webq:1529": {"id": "webq:1529", "question": q, "spoken": True, "verdict": "unmatched", "answer": "A: x; B: y"},
            "webq:2": {"id": "webq:2", "question": "q2", "spoken": True, "verdict": "right", "answer": "z"}}
    from system_eval.bench import qkey
    reads = {("webq", qkey(q), "A: x; B: y"): "asked_back_likely_missing"}
    R.mark_asked_back(recs, "webq", reads)
    assert R.step(recs["webq:1529"]) == "namesake_asked" and R.step(recs["webq:2"]) == "spoken"
    w = R.wrong_of_spoken(recs, "webq", reads)
    assert (w["spoken"], w["wrong"], w["asked_back_likely_missing"], w["asked_back_ids"]) == (1, 0, 1, ["webq:1529"])


# --- after Cowork's hand read: the reached verdicts whose gold is the only candidate (ceiling_unique_0101) ---------
from system_eval import ceiling_unique_0101 as U  # noqa: E402


def _ent(**claims):
    return {"claims": {p: [{"rank": "normal", "mainsnak": {"datavalue": {"type": "wikibase-entityid", "value": {"id": q}}}}
                           for q in qs] for p, qs in claims.items()}}


class _Wd:
    def __init__(self, ents, back):
        self.ents, self.back = ents, back

    def entities(self, qids):
        return {q: self.ents[q] for q in qids if q in self.ents}

    def pointing_at(self, q, limit):
        hits = [{"subj": s, "pid": p, "rank": "normal"} for s, p in self.back.get(q, [])]
        return hits, len(hits)


GOLD = [{"qids": ["Q9"]}]


def test_one_value_forward_back_and_two_hops():
    wd = _Wd({"Q1": _ent(P54=["Q9"], P19=["Q9", "Q8"]), "Q5": _ent(P50=["Q2"]), "Q6": _ent(P50=["Q9", "Q7"]),
              "Q2": _ent(P69=["Q9"])}, {"Q3": [("Q9", "P527")], "Q4": [("Q9", "P527"), ("Q7", "P527")]})
    L = U.Links(wd, GOLD)
    on = lambda st: {"class": "on_item", "statements": st}   # noqa: E731
    assert U.one_value(on([{"item": "Q1", "pid": "P54", "where": "main"}]), L)
    assert not U.one_value(on([{"item": "Q1", "pid": "P19", "where": "main"}]), L)          # one of two values
    assert not U.one_value(on([{"item": "Q1", "pid": "P54", "where": "qualifier P580"}]), L)   # a qualifier: never
    rev = lambda a: {"class": "on_item_rev", "hits": [{"item": "Q9", "pid": "P527", "asked": a}]}   # noqa: E731
    assert U.one_value(rev("Q3"), L) and not U.one_value(rev("Q4"), L)   # Q4: two items point at it
    ff = lambda a: {"class": "two_hops", "two_hops": {"paths": [{"kind": "ff", "first": {"item": a, "pid": "P50"},   # noqa: E731
                                                                 "then": {"pid": "P69"}}]}}
    assert U.one_value(ff("Q5"), L)                      # Q5 -> Q2 -> Q9, one value a hop
    assert not U.one_value(ff("Q6"), L)                  # two middle items: never single


def test_the_one_item_two_named_items_share():
    wd = _Wd({"Q1": _ent(P161=["Q9", "Q7"]), "Q2": _ent(P161=["Q9", "Q8"]), "Q3": _ent(P161=["Q9", "Q7"])}, {})
    assert U.shared({"named": ["Q1", "Q2"]}, U.Links(wd, GOLD))          # Q9 alone is linked to both
    assert not U.shared({"named": ["Q1", "Q3"]}, U.Links(wd, GOLD))      # Q9 and Q7 both are
    assert not U.shared({"named": ["Q1"]}, U.Links(wd, GOLD))            # one named item: never shared
