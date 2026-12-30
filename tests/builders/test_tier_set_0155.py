"""Order 0155: the fresh set's sampler (Cowork's option 2), pinned on planted cases (no store, no model): a line row's
label names one item; a spent pair is never asked, a spent item is asked on another relation; the current classes
take every pair; the shared-name class records its namesakes and how many carry the relation; Palau's shape is
marked; the birth class reads P21 for its French form."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import tier_set_0155 as T  # noqa: E402

END, START = 582, 580


def cur(v, **q):
    return {"best": True, "value": {"entity": v}, **q}


class FakeStore:
    """Q1 "Aland" names one item; Q2 "Borea" shares its label with Q9 (a river that carries no capital); Q3 "Cyra"
    holds a current capital and an ended one with no start (Palau's shape)."""
    LABELS = {"Q1": "Aland", "Q2": "Borea", "Q9": "Borea", "Q3": "Cyra"}

    def __init__(self):
        self.st = {"Q1": {36: [cur("Q10")], 38: [cur("Q11")]},
                   "Q2": {36: [cur("Q20")]},
                   "Q3": {36: [cur("Q30"), {"value": {"entity": "Q31"}, "hot_qualifiers": [[END, "+1993"]]}]}}

    def truthy(self, qid, pid):
        return self.st.get(qid, {}).get(pid, [])

    def label(self, qid, lang):
        return self.LABELS.get(qid)

    def names(self, qid):
        return [f"Name {qid}"]

    def items(self, text):
        return {q for q, lab in self.LABELS.items() if lab == text}


def test_every_unspent_one_item_pair_is_taken_and_a_spent_item_returns_on_another_relation():
    got = T.every_current(FakeStore(), ["Q1", "Q2", "Q3"], "b_current", (36, 38), {("Q1", "P36")}, "s")
    pairs = {(r["qid"], r["pid"]) for r in got}
    assert pairs == {("Q1", "P38"), ("Q3", "P36")}               # Q1's capital is spent; Borea names two items
    assert all(r["namesakes"] == 1 for r in got)
    assert [r for r in got if r["qid"] == "Q3"][0]["palau"] is True
    assert [r for r in got if r["qid"] == "Q1"][0]["palau"] is False


def test_the_shared_name_class_records_namesakes_and_carriers():
    got = T.drawn(FakeStore(), ["Q1", "Q2", "Q3"], "current", "b_current", (36,), 5, set(), "s", True, set())
    assert [(r["qid"], r["cls"], r["namesakes"], r["carry"]) for r in got] == [("Q2", "s_shared", 2, 1)]
    assert got[0]["id"].startswith("s_shared_current_")


def test_palau_needs_an_end_and_no_start():
    k = {"ss": [cur("A"), {"value": {"entity": "B"}, "hot_qualifiers": [[END, "+1993"], [START, "+1980"]]}],
         "now": []}
    k["now"] = [k["ss"][0]]
    assert not T.palau(k)                                         # the other value started: not Palau's shape
    k["ss"][1]["hot_qualifiers"] = [[END, "novalue"]]
    assert not T.palau(k)                                         # an end stated as none is no end (ruling 2)


def test_spent_pairs_read_qid_and_base_qid(tmp_path):
    p = tmp_path / "set.jsonl"
    p.write_text(json.dumps({"qid": "Q1", "pid": "P19"}) + "\n" + json.dumps({"qid": None, "base_qid": "Q2", "pid": "P569"})
                 + "\n" + json.dumps({"qid": "Q3"}) + "\n", encoding="utf-8")
    assert T.spent_pairs([str(p)]) == {("Q1", "P19"), ("Q2", "P569")}


def test_the_birth_class_reads_its_french_form_by_sex(monkeypatch):
    monkeypatch.setattr(T, "sex", lambda st, q: {"Q5": "fr_f"}.get(q))
    monkeypatch.setattr(T.L, "a_fits", lambda st, cls, q, lab, pid: {"id": "Q70", "names": ["Lyon"]})
    cand = {"en": [("Q4", "Ann Lee")], "fr": [("Q6", "Paul Roy"), ("Q5", "Jeanne Roy")]}
    got = T.births(FakeStore(), cand, {("Q4", "P19")}, "s")       # Q4's birth is spent; Q6 states no sex
    assert [(r["qid"], r["text"]) for r in got] == []             # English runs out first: nothing past it is drawn
    got = T.births(FakeStore(), {"en": [("Q4", "Ann Lee")], "fr": cand["fr"]}, set(), "s")
    assert [(r["qid"], r["text"]) for r in got] == [("Q4", "Where was Ann Lee born?"), ("Q5", "Où est née Jeanne Roy ?")]
