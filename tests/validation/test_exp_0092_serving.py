"""Order 0092's read: the report's numbers from synthetic rows (no card): the wall time's median and p90, the first
ask, each stage's median and share, and the calls per ask."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0092_serving as X  # noqa: E402


def row(i, kind, s, times, answer="a", gold=None):
    return {"i": i, "kind": kind, "q": f"q{i}", "gold": gold, "verified": bool(answer), "answer": answer,
            "reason": None if answer else "no_plan", "wall_s": s, "s": s, "times": times, "first": i == 0, "match": None}


def test_the_report_reads_the_stages_and_the_first_ask(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "rows_file", lambda a: tmp_path / f"_exp_0092_{a}.rows.jsonl")
    rows = [row(0, "fresh", 10.0, {"profile": {"s": 8.0, "n": 1}, "wikidata": {"s": 7.0, "n": 17, "fetched": 17}}),
            row(1, "fresh", 4.0, {"profile": {"s": 3.0, "n": 1}, "wikidata": {"s": 2.0, "n": 6, "fetched": 6}}),
            row(2, "gen3", 2.0, {"emit": {"s": 1.0, "n": 1}, "decode:programs": {"s": 0.9, "n": 1, "tokens": 30}}),
            row(3, "gen3", 1.0, {"emit": {"s": 0.5, "n": 1}}, answer=None)]
    X.rows_file("base").write_text("".join(json.dumps(r) + "\n" for r in [{"head": {"arm": "base", "boot_s": 40.0}}] + rows),
                                   encoding="utf-8")
    X.report(str(tmp_path / "rep.json"))
    rep = json.loads((tmp_path / "rep.json").read_text(encoding="utf-8"))["arms"]["base"]
    assert rep["first_ask_s"] == 10.0 and rep["head"]["boot_s"] == 40.0
    a = rep["all"]
    assert a["n"] == 4 and a["median_s"] == 4.0 and a["p90_s"] == 10.0 and a["refused"] == {"no_plan": 1}
    assert a["stages"]["wikidata"]["fetched_per_ask"] == 5.75 and a["stages"]["wikidata"]["asks_with"] == 2
    assert a["stages"]["profile"]["share"] == round(11.0 / 17.0, 3)
    assert a["stages"]["decode:programs"]["tokens_per_ask"] == 7.5
    assert rep["fresh"]["n"] == 2 and rep["gen3"]["n"] == 2
