"""validation/regression_0169.py: each moved row's cause (the rule, the BC year, B's path, not the rule), a change by
the rule judged at the store's precision (not a right answer lost), and the French form among the words."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("regression_0169")
G = pytest.importorskip("regression_0166")


def moved(old, new):
    return {"before": {"answer": old}, "now": {"answer": new}}


@pytest.mark.parametrize("old,new,rec,want", [
    ("1101", "the 12th century", {}, "the rule"),
    ("1101-05-03", "1101", {}, "the rule"),
    ("1250", "the 12th century", {}, "not the rule"),               # not inside it
    ("271 BC", "272 BC", {}, "the BC year"),
    ("1901", "1902", {}, "not the rule"),
    ("1901", "1902", {"worlds_agree": {X.NOTE: {"walked": "1901-05-02", "said": "1902"}}}, "B's path"),
    (None, "the 12th century", {}, "not the rule"),
])
def test_a_moved_rows_cause(old, new, rec, want):
    assert X.cause(moved(old, new), rec) == want


def rows(path, recs):
    path.write_text("".join(json.dumps({"id": i, "text": f"q {i}", "rec": r}) + "\n" for i, r in recs.items()),
                    encoding="utf-8")
    return str(path)


def test_a_change_by_the_rule_judged_at_the_stores_precision_is_not_a_loss(tmp_path, monkeypatch):
    old = rows(tmp_path / "old.jsonl", {"a": {"answer": "1101", "verified": True, "reply": "1101."},
                                        "b": {"answer": "1250", "verified": True, "reply": "1250."},
                                        "c": {"answer": "1300", "verified": True, "reply": "1300."}})
    new = rows(tmp_path / "new.jsonl", {"a": {"answer": "the 12th century", "verified": True, "reply": "the 12th century."},
                                        "b": {"answer": "the 12th century", "verified": True, "reply": "the 12th century."},
                                        "c": {"answer": "1300", "verified": True, "reply": "1300."}})
    qs = tmp_path / "set.jsonl"
    qs.write_text("".join(json.dumps({"id": i, "qid": "Q1", "pid": "P569"}) + "\n" for i in "abc"), encoding="utf-8")
    monkeypatch.setattr(G, "judge", lambda q, rec: "right" if rec.get("answer") in ("1101", "1250") else "none")
    century = [{"time": "1101-01-01T00:00:00Z", "precision": 7}]
    res = X.annotate(G.bench(new, old, str(qs)), new, str(qs), store=lambda qid, pid: century)
    by = {m["id"]: m for m in res["moved rows"]}
    assert res["the same"] == 1 and set(by) == {"a", "b"}
    assert by["a"]["cause"] == "the rule" and by["a"]["at the store's precision"] == "at"
    assert by["a"]["right lost"] is False and by["a"]["new wrong"] is False
    assert by["b"]["cause"] == "not the rule" and by["b"]["right lost"] is True     # 1250 is not in the 12th century
    assert res["right lost"] == 1 and res["moved by cause"] == {"the rule": 1, "not the rule": 1}
