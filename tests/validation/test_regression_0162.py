"""Order 0162's regression on made rows: each change's cause read from one turn's records flag off and on at the same
build, and the flag-on lines (no right answer lost, no new wrong)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import regression_0162 as R  # noqa: E402

OFF = {"seed": "Vincent Fago", "plan": ["date of birth"], "aliased": [["date", "occurred on"]], "trace": [],
       "learned": [], "reason": "retrieval_exhausted"}


def test_each_cause_from_the_records():
    assert R.cause({**OFF, "seed": "zuiho yamaguchi s"}, {**OFF, "seed": "zuiho yamaguchi"}) == \
        "the seed: the possessive (rule 2)"
    assert R.cause({**OFF, "seed": "peck"}, {**OFF, "seed": "ged peck"}) == "the seed: the longer run (rule 3)"
    assert R.cause({**OFF, "seed": "robert"}, {**OFF, "seed": "robert stinson"}) == "the seed: the longer run (rule 3)"
    assert R.cause({**OFF, "seed": "rob"}, {**OFF, "seed": "robert stinson"}) == "the seed (rules 2 and 3)"
    assert R.cause({**OFF, "seed": "victor"}, {**OFF, "seed": None}) == "the seed (rules 2 and 3)"
    assert R.cause(OFF, {**OFF, "seed": "vincent fago", "aliased": [["date of birth", "birth date"]]}) == \
        "the split (rule 1)"                                          # the seed's case alone is no change
    off = {**OFF, "aliased": [], "learned": [{"status": "accepted"}]}
    assert R.cause(off, {**off, "trace": ["Bern is the place of birth of Rolf Knie"], "reason": None}) == \
        "the replan (rule 4)"
    seat = {**OFF, "aliased": [], "reason": "emit_error: unknown slot $N1"}
    assert R.cause(seat, {**seat, "reason": "no_plan"}) == "the seat's slots (rule 3)"
    assert R.cause({**OFF, "aliased": []}, {**OFF, "aliased": [], "reason": "no_plan"}) == \
        "other: retrieval_exhausted -> no_plan"


def test_the_causes_come_from_the_histories(tmp_path):
    qs = {"a": {"id": "a"}}
    old = {"a": ("Q?", {"answer": None, "reason": "retrieval_exhausted", "seed": "X"})}
    new = {"a": ("Q?", {"answer": "y", "reason": None, "seed": "X"})}
    verdict = lambda q, rec, n: "right" if rec.get("answer") else "refused"  # noqa: E731
    assert R.changes(qs, old, new, None, verdict)["by_cause"] == {"other: retrieval_exhausted -> None": 1}
    ho, hn = {"Q?": OFF}, {"Q?": {**OFF, "aliased": [["date of birth", "birth date"]]}}
    assert R.changes(qs, old, new, None, verdict, ho, hn)["by_cause"] == {"the split (rule 1)": 1}
    p = tmp_path / "r.jsonl"
    p.with_name("r.history.jsonl").write_text("\n".join(json.dumps(d) for d in (
        {"question": "Q?", "seed": "a"}, {"question": "Q?", "seed": "b"})) + "\n", encoding="utf-8")
    assert R.history(p) == {"Q?": {"question": "Q?", "seed": "b"}}   # the last turn of a question
    assert R.history(tmp_path / "none.jsonl") == {}


def test_the_flag_on_lines():
    qs = {i: {"id": i} for i in "abc"}
    old = {"a": ("A", {"answer": "x", "reason": None}), "b": ("B", {"answer": None, "reason": "no_plan"}),
           "c": ("C", {"answer": None, "reason": "no_plan"})}
    new = {"a": ("A", {"answer": "x", "reason": None}), "b": ("B", {"answer": "y", "reason": None}),
           "c": ("C", {"answer": "z", "reason": None})}
    truth = {"y": "right", "z": "wrong", "x": "right"}
    verdict = lambda q, rec, n: truth.get(rec.get("answer"), "refused")  # noqa: E731
    out = R.changes(qs, old, new, None, verdict)
    assert out["right_lost"] == [] and out["new_wrong"] == ["c"] and not out["holds"]
    assert [c["id"] for c in out["changes"]] == ["b", "c"]
    new["c"] = ("C", {"answer": None, "reason": "no_plan"})
    new["a"] = ("A", {"answer": None, "reason": "no_plan"})
    out = R.changes(qs, old, new, None, verdict)
    assert out["right_lost"] == ["a"] and out["new_wrong"] == [] and not out["holds"]
