"""tests/validation/test_probe_prominence_0147.py -- the probe names the first of item 4's conditions that fails."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import probe_prominence_0147 as P  # noqa: E402

__wiring__ = "TEST"


class World:
    """A store world: ``name`` hits, in-links per item, labels, and the loop's namesakes for the name."""

    def __init__(self, links: dict, loop=(), too_many=False):
        self.links, self.loop, self.too_many = links, set(loop), too_many

    def namesakes(self, name):
        return {q: [] for q in self.loop}

    def ask(self, req):
        if req["op"] == "name":
            if self.too_many:
                return {"too_many": 999}
            return {"hits": [{"id": q, "how": "exact", "kind": 0, "lang": "en"} for q in self.links]}
        if req["op"] == "pointing_at":
            return {"total": self.links[req["value"]]}
        return {"names": [["en", 0, req["id"].lower()]]}


def test_each_condition_is_named():
    assert P.probe(World({"Q1": 5000, "Q2": 10}, too_many=True), "x", "en")["fails"] == "too_many"
    assert P.probe(World({"Q1": 50, "Q2": 1}, loop={"Q1", "Q2"}), "x", "en")["fails"] == "floor"
    assert P.probe(World({"Q1": 500, "Q2": 100}, loop={"Q1", "Q2"}), "x", "en")["fails"] == "ratio"
    assert P.probe(World({"Q1": 5000, "Q2": 10}, loop={"Q2", "Q3"}), "x", "en")["fails"] == "not_in_loop_namesakes"
    assert P.probe(World({"Q1": 5000, "Q2": 10}, loop={"Q1"}), "x", "en")["fails"] == "not_shared_in_loop"
    got = P.probe(World({"Q1": 5000, "Q2": 10}, loop={"Q1", "Q2"}), "x", "en")
    assert got["fails"] is None and got["taken"] == "Q1" and got["ratio"] == 500.0
    assert got["top4"][0] == {"id": "Q1", "in_links": 5000, "label": "q1", "in_loop_namesakes": True}


def test_asked_back_claims_once_each_in_order():
    rows = [{"claim": "a", "verdict": "which", "want_subj": "A", "lang": "en"},
            {"claim": "a", "verdict": "which", "want_subj": "A", "lang": "en"},
            {"claim": "b", "verdict": "no", "want_subj": "B", "lang": "en"},
            {"claim": "c", "verdict": "which", "want_subj": "C", "lang": "fr"}]
    assert P.asked_back(rows) == [("a", "A", "en"), ("c", "C", "fr")]


def test_the_committed_log_holds_no_name_and_no_label():
    g = {"claim": "en_n3", "name": "Some Name", "lang": "en", "loop_namesakes": 2, "too_many": False, "candidates": 3,
         "top4": [{"id": "Q1", "in_links": 900, "label": "Some Name", "in_loop_namesakes": True}], "fails": "ratio"}
    out = P.bare(g)
    assert "name" not in out and out["top4"] == [{"id": "Q1", "in_links": 900, "in_loop_namesakes": True}]
    assert out["fails"] == "ratio" and g["name"] == "Some Name"           # the local record keeps it
