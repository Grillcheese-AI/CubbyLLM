"""Order 0162's regression on made rows: each change's cause read from the two turns' records, and the flag-on lines
(no right answer lost, no new wrong)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import regression_0162 as R  # noqa: E402

TABLE = {"by_label": {"place of birth": {"P19"}, "date of birth": {"P569"}},
         "by_alias": {"birthplace": {"P19"}, "birth date": {"P569"}, "date": {"P585"}}}


def test_each_cause_from_the_records():
    b = {"seed": "zuiho yamaguchi s", "plan": ["birthplace"], "reason": "retrieval_exhausted"}
    assert R.cause(b, {**b, "seed": "zuiho yamaguchi"}, TABLE) == "the seed (rules 2 and 3)"
    r = {**b, "aliased": [["birthplace", "place of birth"]], "reason": None}
    assert R.cause(b, r, TABLE) == "the replan (rule 4)"
    r = {**b, "aliased": [["date", "date of birth"]]}                 # two properties: not the replan's
    assert R.cause(b, r, TABLE) == "the split (rule 1)"
    assert R.cause(b, {**b, "reason": "no_plan"}, TABLE) == "other: retrieval_exhausted -> no_plan"


def test_the_flag_on_lines():
    qs = {i: {"id": i} for i in "abc"}
    old = {"a": ("A", {"answer": "x", "reason": None}), "b": ("B", {"answer": None, "reason": "no_plan"}),
           "c": ("C", {"answer": None, "reason": "no_plan"})}
    new = {"a": ("A", {"answer": "x", "reason": None}), "b": ("B", {"answer": "y", "reason": None}),
           "c": ("C", {"answer": "z", "reason": None})}
    truth = {"y": "right", "z": "wrong", "x": "right"}
    verdict = lambda q, rec, n: truth.get(rec.get("answer"), "refused")  # noqa: E731
    out = R.changes(qs, old, new, None, verdict, TABLE)
    assert out["right_lost"] == [] and out["new_wrong"] == ["c"] and not out["holds"]
    assert [c["id"] for c in out["changes"]] == ["b", "c"]
    new["c"] = ("C", {"answer": None, "reason": "no_plan"})
    new["a"] = ("A", {"answer": None, "reason": "no_plan"})
    out = R.changes(qs, old, new, None, verdict, TABLE)
    assert out["right_lost"] == ["a"] and out["new_wrong"] == [] and not out["holds"]
