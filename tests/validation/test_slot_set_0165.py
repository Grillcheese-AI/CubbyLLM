"""Order 0165's set builder on a made store (`validation/builders/slot_set_0165.py`; Cowork, 2026-12-26 16:18)."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
S = pytest.importorskip("slot_set_0165")

FEMALE, MALE = "Q6581072", "Q6581097"
DAY = {"wikibase:timePrecision": "11"}       # a value node at day precision (as 0164's test)


class Store:
    """Persons Q0..Qn named "P<n>": the even male, the odd female, Q3 with no sex stated; each born and died in Q100
    with one best date; "Shared" names two items; Q7 has two best dates of birth."""

    def items(self, label):
        return {"Q901", "Q902"} if label == "Shared" else {f"Q{label[1:]}"} if label.startswith("P") else set()

    def truthy(self, qid, pid):
        k = int(qid[1:])
        if pid == 21:
            return [] if k == 3 else [{"value": {"entity": MALE if k % 2 == 0 else FEMALE}}]
        if pid in (19, 20):
            return [{"value": {"entity": "Q100"}, "best": True, "rank": 1}]
        if pid in (569, 570):
            v = {"typed": ["+1900-05-0%dT00:00:00Z" % (1 if pid == 569 else 2), "xsd:dateTime"]}
            return [{"value": v, "value_node": "n", "best": True, "rank": 1}] * (2 if k == 7 and pid == 569 else 1)
        return []

    def names(self, qid):
        return ["Hagerstown"] if qid == "Q100" else []

    def entity(self, qid):
        return {"nodes": {"n": DAY}}


def census(n=200, outcome="same"):
    return [{"pid": pid, "subject": f"P{k}", "qid": f"Q{k}", "wiki": ["x"], "outcome": outcome}
            for pid in ("P19", "P20", "P569", "P570") for k in range(n)]


def test_five_a_wording_once_a_subject_in_the_wordings_order():
    got = S.build(Store(), census(), "salt", set(), set())
    assert [r["cls"] for r in got] == [c for c in S.WORDINGS for _ in range(5)] and len(got) == 70
    assert len({r["subj"] for r in got}) == 70
    for r in got:
        pid, lang, asks = S.WORDINGS[r["cls"]]
        assert r["pid"] == pid and r["lang"] == lang and r["block"] == "first" and r["truth"]
        assert r["text"] == asks[r["form"]].replace("{S}", r["subj"])


def test_a_gendered_wording_takes_the_items_form_and_never_a_sex_unstated():
    got = S.build(Store(), census(), "salt", set(), set())
    for r in got:
        k = int(r["qid"][1:])
        if "*" not in S.WORDINGS[r["cls"]][2]:
            assert k != 3 and r["form"] == ("m" if k % 2 == 0 else "f")


def test_spent_pairs_and_subjects_are_out_and_one_best_value_only():
    spent = {("Q0", "P570"), ("Q2", "P569")}
    used = {"P4", "P6"}
    got = S.build(Store(), census(30) + [{"pid": "P569", "subject": "Shared", "qid": "Q901", "wiki": ["x"],
                                          "outcome": "same"}], "salt", spent, used)
    keys = {(r["qid"], r["pid"]) for r in got}
    assert not keys & spent and not {"P4", "P6", "Shared"} & {r["subj"] for r in got}
    assert ("Q7", "P569") not in keys                     # two best dates of birth: not one best value


def test_only_the_census_rows_that_are_the_same():
    assert S.build(Store(), census(outcome="differ"), "salt", set(), set()) == []


def test_the_salt_moves_the_draw_and_a_salt_draws_the_same():
    a = S.build(Store(), census(), "one", set(), set())
    assert S.build(Store(), census(), "one", set(), set()) == a
    assert [r["subj"] for r in S.build(Store(), census(), "two", set(), set())] != [r["subj"] for r in a]


def test_the_wordings_are_item_0s_fourteen():
    assert len(S.WORDINGS) == 14
    assert sum(lang == "fr" for _p, lang, _a in S.WORDINGS.values()) == 10
    assert all("{S}" in t for _p, _l, asks in S.WORDINGS.values() for t in asks.values())


def test_main_writes_the_set_and_its_meta(tmp_path, monkeypatch):
    c = tmp_path / "census.rows.jsonl"
    c.write_text("".join(json.dumps(r) + "\n" for r in census(120)), encoding="utf-8")
    sp = tmp_path / "old" / "x" / "set.jsonl"
    sp.parent.mkdir(parents=True)
    sp.write_text(json.dumps({"qid": "Q1", "pid": "P19", "subj": "P1"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(S.W.F.L, "Store", Store)
    assert S.main([str(c), str(tmp_path / "out"), "--salt", "s", "--spent", str(sp)]) == 0
    rows = [json.loads(x) for x in open(tmp_path / "out" / "set.jsonl", encoding="utf-8")]
    meta = json.load(open(tmp_path / "out" / "set.meta.json", encoding="utf-8"))
    assert len(rows) == 70 and "P1" not in {r["subj"] for r in rows}
    assert meta["spent"] == ["old/x/set.jsonl"] and meta["spent_subjects"] == 1 and meta["per"] == 5
