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


def test_an_unseen_wording_and_its_gendered_form():
    e = {"lang": "fr", "relation": "place of birth", "rows": 1, "m": "Où naquit {S} ?", "f": "Où naquit {S} ?"}
    assert W.unseen_wording(0, e) == ("unseen_00", "fr", {"*": "Où naquit {S} ?"})
    e2 = {**e, "m": "Il est né où, {S} ?", "f": "Elle est née où, {S} ?"}
    assert W.unseen_wording(3, e2)[2] == {"m": "Il est né où, {S} ?", "f": "Elle est née où, {S} ?"}


def test_every_property_has_wordings_from_0162s_set():
    assert {p: bool(v) for p, v in W.WORDINGS.items()} == {"P19": True, "P20": True, "P569": True, "P570": True}
    assert ("dod_poss", "en", {"*": "What is {S}'s date of death?"}) in W.WORDINGS["P570"]


def test_unseen_rows_come_beyond_the_classes_and_alternate_or_keep_their_class(tmp_path):
    census = rows("P19", outcome="same", n=60)
    replay = [dict(r, subject=f"D{k}", qid=f"Q{k}", wiki="Elsewhere") for k, r in enumerate(rows("P19", "worlds_disagree", n=60))]
    st = Store()
    st.items = lambda label: {f"Q{label[1:]}"} if label[:1] in "PD" else set()
    unseen = [{"lang": "en", "relation": "place of birth", "rows": 4, "m": "Whence came {S}?", "f": "Whence came {S}?",
               "class": None},
              {"lang": "en", "relation": "place of birth", "rows": 2, "m": "Birth town of {S}?", "f": "Birth town of {S}?",
               "class": "disagree"}]
    got = W.build(st, census, replay, "salt", set(), unseen, sizes=(5, 5, 0))
    main = [r for r in got if not r.get("unseen")]
    extra = [r for r in got if r.get("unseen")]
    assert len(main) == 10 and all(r["wording_class"] in {c for c, _l, _a in W.WORDINGS["P19"]} for r in main)
    assert [r["group"] for r in extra] == ["agree", "disagree", "agree", "disagree", "disagree", "disagree"]
    assert [r["wording"] for r in extra] == ["Whence came {S}?"] * 4 + ["Birth town of {S}?"] * 2
    assert len({r["subj"] for r in got}) == len(got)
    f = tmp_path / "u.json"
    f.write_text('[{"lang": "en", "relation": "place of birth", "rows": 1, "m": "X {S}?", "f": "X {S}?", "class": "x"}]')
    with pytest.raises(SystemExit):
        W.read_unseen(str(f))
