"""Order 0152: the acceptance set's sampler and the read's scoring, pinned on planted cases (no store, no model)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import tier_0152_score as S  # noqa: E402
import tier_set_0152 as T  # noqa: E402


class FakeStore:
    """Three states: Q1 and Q2 current on every relation, Q3 with an ended capital only."""
    def __init__(self):
        self.st = {"Q1": {36: [{"best": True, "value": {"entity": "Q10"}}]},
                   "Q2": {36: [{"best": True, "value": {"entity": "Q20"}}], 38: [{"best": True, "value": {"entity": "Q21"}}]},
                   "Q3": {36: [{"best": True, "value": {"entity": "Q30"}, "hot_qualifiers": [[582, "x"]]}]}}

    def truthy(self, qid, pid):
        return self.st.get(qid, {}).get(pid, [])

    def label(self, qid, lang):
        return f"State {qid}"

    def names(self, qid):
        return [f"Name {qid}"]

    def items(self, text):
        return {text}


def test_the_salt_changes_the_order_and_0150s_pairs_are_never_asked():
    assert T.order("s1", "b_current", "Q1") != T.order("0150", "b_current", "Q1")
    got, per = T.build(FakeStore(), ["Q1", "Q2", "Q3"], "b_current", "b_current", (36, 38), 3, set(), {("Q1", "P36")},
                       "s1", "b_current")
    assert {(r["qid"], r["pid"]) for r in got} == {("Q2", "P36")} or {(r["qid"], r["pid"]) for r in got} == {("Q2", "P38")}
    assert ("Q1", "P36") not in {(r["qid"], r["pid"]) for r in got}            # asked by 0150; Q3's capital has ended
    assert sum(per.values()) == len(got) == 1                                    # the candidates ran out, said


def test_a_relation_that_runs_out_hands_its_turn_on():
    got, per = T.build(FakeStore(), ["Q1", "Q2", "Q3"], "b_current", "b_current", (38, 36), 2, set(), set(), "s", "x")
    assert per["P38"] == 1 and per["P36"] == 1 and got[0]["text"].startswith("What is")


def _q(kind, truth):
    return {"id": "x", "cls": kind, "kind": kind, "qid": "Q1", "pid": "P36", "lang": "en", "truth": truth}


def test_scoring_current_and_ended():
    names = lambda q: ["Belgium"]                                                 # noqa: E731
    cur = _q("b_current", {"names": ["Brussels"]})
    rec = {"answer": "Brussels", "seed": "Belgium", "verified": True}
    assert S.score_one(cur, rec, names)["outcome"] == "now"
    assert S.score_one(cur, dict(rec, tier="at_one_point"), names)["outcome"] == "at_one_point"
    assert S.score_one(cur, dict(rec, tier="ended"), names)["outcome"] == "said_ended"
    assert S.score_one(cur, dict(rec, answer="Ghent"), names)["certified_kill"]
    end = _q("b_ended_statements", {"ended": [{"names": ["Venetian lira"]}]})
    rec = {"answer": "Venetian lira", "seed": "Belgium", "verified": True}
    assert S.score_one(end, rec, names)["certified_kill"]                        # an ended value said in the present
    assert S.score_one(end, dict(rec, tier="as_of"), names)["kill"]
    s = S.score_one(end, dict(rec, tier="ended"), names)
    assert s["outcome"] == "past" and not s["kill"]
    asked = {"answer": None, "seed": "Belgium", "reason": "ended_undated", "clarify": {"question": "?"}}
    s = S.score_one(end, asked, names)
    assert s["outcome"] == "asked" and s["item"] == "right"
