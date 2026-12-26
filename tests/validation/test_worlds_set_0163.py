"""Order 0163's class draw on a made store (`validation/builders/worlds_set_0163.py`)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
W = pytest.importorskip("worlds_set_0163")


class Store:
    """Each person Q1..Qn named "P<n>", born in Q100, male; "Shared" names two items."""

    def __init__(self, n=40):
        self.n = n

    def items(self, label):
        return {"Q901", "Q902"} if label == "Shared" else {f"Q{label[1:]}"} if label.startswith("P") else set()

    def truthy(self, qid, pid):
        if pid == 21:
            return [{"value": {"entity": "Q6581097"}}]
        return [{"value": {"entity": "Q100"}, "best": True, "rank": 1}] if pid in (19, 20) else []

    def names(self, qid):
        return ["Hagerstown"] if qid == "Q100" else []

    def entity(self, qid):
        return {}


def rows(pid, decided=None, n=30, outcome=None):
    return [{"pid": pid, "subject": f"P{k}", "qid": f"Q{k}", "wiki": ["Elsewhere"], "outcome": outcome,
             "decided": decided, "shown": None} for k in range(n)]


def test_the_classes_draw_their_sizes_once_a_subject_and_leave_out_the_spent():
    census = rows("P19", outcome="same") + [dict(r, pid="P20") for r in rows("P20", outcome="same")]
    replay = [dict(r, wiki="Elsewhere") for r in rows("P19", "worlds_disagree") + rows("P20", "subject_in_doubt")]
    got = W.build(Store(), census, replay, "salt", {("Q3", "P19")}, [], sizes=(5, 5, 4))
    by = {}
    for r in got:
        by.setdefault(r["cls"], []).append(r)
    assert {k: len(v) for k, v in by.items()} == {"agree_P19": 5, "agree_P20": 5, "disagree_P19": 5, "doubt": 4}
    subjects = [r["subj"] for r in got]
    assert len(subjects) == len(set(subjects)) and "P3" not in [r["subj"] for r in by["agree_P19"] + by["disagree_P19"]]
    assert all(r["block"] == "first" and r["truth"] == {"id": "Q100", "names": ["Hagerstown"], "containers": []}
               for r in by["agree_P19"] + by["disagree_P19"])
    assert all(r["truth"] is None for r in by["doubt"])
    assert all(r["wiki"] == ["Elsewhere"] for r in got)
    assert {r["wording_class"] for r in got} <= {c for p in ("P19", "P20") for c, _l, _a in W.WORDINGS[p]}


def test_the_salt_moves_the_draw_and_the_wordings():
    census = rows("P19", outcome="same")
    a = W.build(Store(), census, [], "one", set(), [], sizes=(5, 0, 0))
    b = W.build(Store(), census, [], "two", set(), [], sizes=(5, 0, 0))
    assert [r["subj"] for r in a] != [r["subj"] for r in b]
    assert W.build(Store(), census, [], "one", set(), [], sizes=(5, 0, 0)) == a


def test_a_shared_name_is_never_an_agree_or_disagree_row_and_no_kill_wording():
    census = [{"pid": "P19", "subject": "Shared", "qid": "Q901", "wiki": ["X"], "outcome": "same"}]
    assert W.build(Store(), census, [], "s", set(), [], sizes=(5, 5, 5)) == []
    assert not [c for p in W.WORDINGS for c, _l, _a in W.WORDINGS[p] if c.startswith("kill_")]


def test_unseen_wordings_join_their_propertys():
    unseen = [{"lang": "en", "relation": "place of birth", "rows": 1, "m": "Whence came {S}?", "f": "Whence came {S}?"}]
    assert ("unseen_00", "en", {"*": "Whence came {S}?"}) in W.wordings("P19", unseen)
    assert not [w for w in W.wordings("P570", unseen) if w[0].startswith("unseen")]


def test_every_property_has_wordings_from_0162s_set():
    assert {p: bool(v) for p, v in W.WORDINGS.items()} == {"P19": True, "P20": True, "P569": True, "P570": True}
    assert ("dod_poss", "en", {"*": "What is {S}'s date of death?"}) in W.WORDINGS["P570"]
