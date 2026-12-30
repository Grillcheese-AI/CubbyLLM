"""Order 0169's count (`validation/count_0169.py`): a date said finer than the store holds it is found, at each
precision, on made reads and a made store."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
C = pytest.importorskip("count_0169")


def s(time, p):
    return {"time": time, "precision": p}


@pytest.mark.parametrize("said, held, want", [
    ("1101", [s("+1101-01-01", 7)], ("finer than the store", 7)),          # a century said as a year
    ("0680", [s("+0680-01-01", 8)], ("finer than the store", 8)),          # a decade said as a year
    ("1341-12-01", [s("+1341-12-01", 10)], ("finer than the store", 10)),  # a month said as a day
    ("1090", [s("+1090-01-01", 9)], ("at its precision or coarser", 9)),
    ("1208", [s("+1208-05-30", 11)], ("at its precision or coarser", 11)),
    ("1912-06-21", [s("+1912-06-21", 11)], ("at its precision or coarser", 11)),
    ("272 BC", [s("-0271-01-01", 9)], ("at its precision or coarser", 9)),  # the RDF dump's BC numbering
    ("-0645", [s("-0644-01-01", 9)], ("at its precision or coarser", 9)),  # the wiki world's signed BC year
    ("-0645", [], ("the store holds no date", None)),
    ("1881-12-23", [s("+1880-12-23", 11)], ("not in the store", None)),
    ("1101", [], ("the store holds no date", None)),
])
def test_the_verdict_at_each_precision(said, held, want):
    assert C.verdict(said, held) == want


def test_the_source_of_an_answer():
    fetched = {"fetched": [["1101 is the date of birth of X", "wikidata"]]}
    assert C.source(fetched, "1101", [], []) == "live facts"
    assert C.source({**fetched, "id_read": {"qid": "Q1"}}, "1101", [], []) == "id read"
    assert C.source({}, "1108", ["CB_WIKI_LOOSE_DATES"], ["c. 1108"]) == "wiki world"
    assert C.source({}, "1108", [], ["c. 1108"]) == "boot store"
    assert C.source({}, "-0645", ["CB_WIKI_LOOSE_DATES"], ["c. 645 BC"]) == "wiki world"


def test_the_count_on_made_reads(tmp_path):
    reads, benches = tmp_path / "logs", tmp_path / "benches" / "x"
    reads.mkdir(), benches.mkdir(parents=True)
    rows = [{"id": "a", "text": "When was A born?", "qid": "Q1", "pid": "P569", "subj": "A"},
            {"id": "b", "text": "When was B born?", "qid": None, "pid": "P569", "subj": "B"},
            {"id": "c", "text": "When was C born?", "qid": "Q3", "pid": "P569", "subj": "C"}]
    (benches / "set.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    recs = [{"id": "a", "text": rows[0]["text"], "rec": {"answer": "1101", "verified": True,
                                                         "fetched": [["1101 is the date of birth of A", "wikidata"]]}},
            {"id": "b", "text": rows[1]["text"], "rec": {"answer": "1950", "verified": True, "fetched": []}},
            {"id": "c", "text": rows[2]["text"], "rec": {"answer": None, "verified": False}}]
    (reads / "acc_2026-12-26.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    (reads / "old_2026-12-20.jsonl").write_text(json.dumps(recs[0]) + "\n", encoding="utf-8")
    store = {("Q1", "P569"): [s("+1101-01-01", 7)], ("Q2", "P569"): [s("+1950-01-01", 9)]}
    out = C.count(str(reads), str(tmp_path / "benches"), "2026-12-25", lambda q, p: store.get((q, p), []),
                  lambda n: ["Q2"] if n == "B" else [])
    assert out["reads"] == 1 and out["answers"] == 2 and out["finer"] == 1
    assert out["finer rows"][0]["said"] == "1101" and out["finer rows"][0]["held"] == "century"
    assert {(b["source"], b["verdict"]) for b in out["by"]} == {("live facts", "finer than the store"),
                                                                 ("boot store", "at its precision or coarser")}
