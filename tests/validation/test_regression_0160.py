"""Order 0160's regression: its rules on made reads (no row changes; a reason alone changed breaks it; a right answer
lost and a new wrong; each change's cause by 0160's rules)."""
import json
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation"),
                os.path.join(os.path.dirname(__file__), "..", "..", "validation", "builders")]
import regression_0160 as R  # noqa: E402

from cubbyllm.reasoning.everyday import EverydayForms  # noqa: E402
import pytest  # noqa: E402
from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE  # noqa: E402
needs_property_table = pytest.mark.skipif(not PROPERTY_TABLE.exists(), reason="needs the built Wikidata property table")


def write(path, recs):
    path.write_text("".join(json.dumps({"id": i, "text": t, "rec": r}) + "\n" for i, (t, r) in recs.items()),
                    encoding="utf-8")
    return path


def test_no_row_changes_and_a_reason_alone_breaks_it(tmp_path):
    base = {"a": ("Q?", {"answer": "X", "reason": None}), "b": ("Q2?", {"answer": None, "reason": "no_plan"})}
    old, same = write(tmp_path / "old.jsonl", base), write(tmp_path / "same.jsonl", base)
    assert R.unchanged(same, old, 2)["holds"]
    moved = write(tmp_path / "moved.jsonl", {**base, "b": ("Q2?", {"answer": None, "reason": "time_mismatch"})})
    out = R.unchanged(moved, old, 2)
    assert not out["holds"] and [x["id"] for x in out["reason_only"]] == ["b"] and not out["changed"]
    assert R.unchanged(moved, old, 3) is None                       # not all read yet


@needs_property_table
def test_a_right_lost_and_a_new_wrong_with_their_causes():
    with R.stage_on():
        ev = EverydayForms()
    ro = {"a": ("What is the birthplace of Victor Hugo?", {"answer": None, "reason": "time_mismatch"}),
          "b": ("Où est décédé Victor Hugo ?", {"answer": None, "reason": "entity_unresolved"}),
          "c": ("Where was Victor Hugo born?", {"answer": "Besançon", "reason": None})}
    rn = {"a": (ro["a"][0], {"answer": "Besançon", "reason": None}), "b": (ro["b"][0], {"answer": "Lyon", "reason": None}),
          "c": (ro["c"][0], {"answer": None, "reason": "no_plan"})}
    verdict = {("a", "Besançon"): "right", ("b", "Lyon"): "wrong", ("c", "Besançon"): "right"}
    qs = {i: {"id": i} for i in "abc"}
    out = R.changes(qs, ro, rn, None, ev, lambda q, rec, n: verdict.get((q["id"], rec.get("answer")), "refused"))
    assert out["right_lost"] == ["c"] and out["new_wrong"] == ["b"] and not out["holds"]
    got = {x["id"]: x["cause"] for x in out["changes"]}
    assert got["a"] == "the noun rule (the table's names)" and got["b"] == "a 0160 form: Où est décédé {S} ?"
