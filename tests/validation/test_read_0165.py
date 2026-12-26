"""Order 0165's scorer, bench guards and regression comparer, on made rows (`validation/score_0165.py`,
`bench_0165.py`, `regression_0165.py`)."""
from __future__ import annotations

import json
import pathlib
import sys
from types import SimpleNamespace

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
S = pytest.importorskip("score_0165")
G = pytest.importorskip("regression_0165")

TRUTH = {"date": "1912-06-23", "said": "23 June 1912"}


def q(i, cls="en_dob_know"):
    return {"id": f"{cls}_{i:03d}", "cls": cls, "pid": "P569", "lang": "en", "subj": f"P{i}", "truth": TRUTH,
            "wiki": [], "wiki_kind": None}


def rec(answer=None, reason=None, verified=None):
    return {"answer": answer, "verified": bool(answer) if verified is None else verified, "reason": reason,
            "reply": answer or "I don't know.", "branches": []}


def test_a_slot_in_the_reason_is_a_kill_and_breaks_the_line():
    qs = [q(0), q(1), q(2)]
    rows = {qs[0]["id"]: {"rec": rec("23 June 1912")},
            qs[1]["id"]: {"rec": rec(reason="plan_wants_a_number_not_in_the_question")},
            qs[2]["id"]: {"rec": rec(reason="emit_error: unknown slot $N1")}}
    out = S.score(qs, rows, "served")
    assert out["rows"][qs[0]["id"]]["outcome"] == "right" and not out["rows"][qs[1]["id"]]["slot_in_reason"]
    assert [k["why"] for k in out["kills"]] == ["a turn ending in an internal slot"]
    assert out["lines"]["slot in the reason"] == 1 and not out["lines"]["every turn an answer or a refusal naming no slot"]
    assert out["lines"]["answered right"] == 1


def test_a_wrong_value_certified_and_a_missing_read_are_kills():
    qs = [q(0), q(1)]
    out = S.score(qs, {qs[0]["id"]: {"rec": rec("1 May 1900")}}, "stage")
    assert sorted(k["why"] for k in out["kills"]) == ["a wrong answer certified", "no read"]
    assert not out["lines"]["every turn an answer or a refusal naming no slot"]


def test_every_turn_answered_or_refused_without_a_slot_holds_the_line():
    qs = [q(0), q(1)]
    out = S.score(qs, {qs[0]["id"]: {"rec": rec("23 June 1912")}, qs[1]["id"]: {"rec": rec(reason="time_mismatch")}},
                  "served")
    assert out["lines"]["every turn an answer or a refusal naming no slot"] and not out["kills"]
    assert out["classes"]["refused by reason"] == {"time_mismatch": 1}


def test_the_bench_reads_only_the_pinned_set_and_names_its_lock(tmp_path, monkeypatch):
    B = pytest.importorskip("bench_0165")
    monkeypatch.setattr(B, "SET_SHA_PINNED", "")
    with pytest.raises(SystemExit, match="not pinned"):
        B.main(["--arm", "served", "--set", "x/0165/set.jsonl", "--out", "o.jsonl"])
    other = tmp_path / "set.jsonl"
    other.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(B, "SET_SHA_PINNED", "0" * 64)
    with pytest.raises(SystemExit, match="not the pinned one"):
        B.main(["--arm", "served", "--set", str(other), "--out", str(tmp_path / "o.jsonl")])
    a = SimpleNamespace(set="benches/dates_0164/acceptance/set.jsonl", arm="served", wiki_dates=True, worlds_agree=False)
    assert B.holder(a) == "code-a: 0165 (served, dates_0164/acceptance, CB_WIKI_DATES)"


def test_the_regression_names_item_2_and_counts_a_right_lost_and_a_new_wrong():
    b_recs = {"a": rec(reason="emit_error: unknown slot $N1"), "b": rec("x"), "c": rec(reason="no_plan"),
              "d": rec(reason="time_mismatch")}
    a_recs = {"a": rec(reason="plan_wants_a_number_not_in_the_question"), "b": rec(reason="retrieval_exhausted"),
              "c": rec("y"), "d": rec(reason="time_mismatch")}
    b_score = {"rows": {"a": {"outcome": "refused emit_error"}, "b": {"outcome": "right"},
                        "c": {"outcome": "refused no_plan"}, "d": {"outcome": "refused time_mismatch"}}}
    a_score = {"rows": {"a": {"outcome": "refused plan_wants_a_number_not_in_the_question"},
                        "b": {"outcome": "refused retrieval_exhausted"},
                        "c": {"outcome": "wrong", "kill": "a wrong answer certified", "at": ["wrong"]},
                        "d": {"outcome": "refused time_mismatch"}}}
    got = G.compare(b_recs, b_score, a_recs, a_score)
    assert got["rows"] == 4 and got["by_cause"] == {"item 2": 1, "other": 2}
    assert [r["id"] for r in got["right_lost"]] == ["b"] and [r["id"] for r in got["new_wrong"]] == ["c"]
    assert got["line"] == {"no right answer lost": False, "no new wrong": False, "every row read": True}


def test_the_regression_reads_0162s_certified_wrong(tmp_path):
    assert G.wrong({"certified_wrong": True}) and G.wrong({"answered": True, "at": ["wrong"]})
    assert not G.wrong({"outcome": "refused no_plan", "at": []})
    for name, rows in (("b", {"a": rec(reason="emit_error: unknown slot $N1")}),
                       ("a", {"a": rec(reason="plan_wants_a_number_not_in_the_question")})):
        (tmp_path / f"{name}.jsonl").write_text(json.dumps({"id": "a", "rec": rows["a"]}) + "\n", encoding="utf-8")
        (tmp_path / f"{name}.score.json").write_text(json.dumps({"rows": {"a": {"outcome": "refused"}}}),
                                                    encoding="utf-8")
    out = tmp_path / "reg.json"
    assert G.main([str(tmp_path / "b.jsonl"), str(tmp_path / "b.score.json"), str(tmp_path / "a.jsonl"),
                   str(tmp_path / "a.score.json"), "--out", str(out)]) == 0
    assert json.load(open(out, encoding="utf-8"))["by_cause"] == {"item 2": 1}
