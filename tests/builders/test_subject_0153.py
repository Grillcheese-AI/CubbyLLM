"""Order 0153: the scorer's two faults, pinned on planted cases (no store, no model)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import subject_0153_score as S  # noqa: E402
from cubbyllm.reasoning import place_subject as P  # noqa: E402


def test_a_word_of_the_name_is_an_inner_word_and_the_whole_name_is_not():
    assert S.inner_word("walker", "George Herbert Walker III")
    assert S.inner_word("george herbert", "George Herbert Walker III")
    assert not S.inner_word("George Herbert Walker III", "George Herbert Walker III")
    assert not S.inner_word("southgate", "George Herbert Walker III") and not S.inner_word(None, "x")


def test_a_relations_wording_seeded_is_counted(monkeypatch):
    class Rel:
        def relations(self, t):
            return ["date of birth"] if t.lower() == "date of birth" else []
    monkeypatch.setattr(P, "_REL", Rel())
    assert S.relation_seed("date of birth") and not S.relation_seed("Ava Roth") and not S.relation_seed(None)


class FakeStore:
    """Two names: "Siam" (the ended kingdom by label, Thailand by alias, capitals differ); "Gambie" (two labels,
    currencies differ); "Uno" (one item)."""
    HITS = {"siam": [("Q1", 0), ("Q2", 1), ("Q3", 0)], "gambie": [("Q4", 0), ("Q5", 0)], "uno": [("Q6", 0)]}
    VALS = {("Q1", 36): ["Q10", "Q11"], ("Q2", 36): ["Q11"], ("Q4", 38): ["Q20"], ("Q5", 38): ["Q21"], ("Q6", 36): ["Q30"]}

    def ask(self, req):
        return {"hits": [{"id": q, "kind": k, "how": "exact"} for q, k in self.HITS.get(req["text"].lower(), [])]
                + [{"id": "Q99", "kind": 0, "how": "typo1"}]}

    def truthy(self, qid, pid):
        return [{"value": {"entity": v}} for v in self.VALS.get((qid, pid), [])]


def test_the_namesakes_counted_on_every_name_and_on_labels():
    import namesakes_0153 as N
    st = FakeStore()
    siam, gambie, uno = N.count(st, "Siam", 36), N.count(st, "Gambie", 38), N.count(st, "Uno", 36)
    assert (siam["named"], siam["carrying"], siam["differ"]) == (3, 2, True)          # the typo1 hit is not counted
    assert (siam["named_label"], siam["carrying_label"]) == (2, 1)                    # Thailand only by alias
    assert N.shared(siam) and not N.shared(siam, by_label=True)
    assert N.shared(gambie) and N.shared(gambie, by_label=True)
    assert not N.shared(uno) and not N.shared(uno, by_label=True)


def test_a_value_said_on_a_shared_name_is_the_added_kill_and_an_ask_back_is_not():
    ns = {"named": 2, "carrying": 2, "differ": True, "named_label": 2, "carrying_label": 2, "differ_label": True}
    said = S.shared_outcome(ns, {"answer": "dalasi"}, False)
    asked = S.shared_outcome(ns, {"answer": None, "clarify": "Which Gambia?"}, False)
    assert said == {"shared": "said_on_shared", "said_on_shared": True}
    assert asked == {"shared": "asked_back", "said_on_shared": False}
    agree = dict(ns, differ=False)
    assert S.shared_outcome(agree, {"answer": "Paris"}, False) == {"shared": "agreed_said_once", "said_on_shared": False}
    one = dict(ns, carrying=1)
    assert S.shared_outcome(one, {"answer": "Paris"}, False) == {"shared": None, "said_on_shared": False}
