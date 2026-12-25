"""Order 0159's regression, its rules on made reads (no store, no model): on 0155's 206, a row that moves outside the
French birth rows breaks the line, a French birth row that turns wrong breaks it, one that turns right does not;
0155's two kills and a current row read as the past break it; a read not all there is skipped."""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import regression_0159 as R  # noqa: E402

PARIS = {"id": "Q90", "names": ["Paris"]}
QS = {"r_birth_001": {"id": "r_birth_001", "cls": "r_birth", "lang": "fr", "qid": "Q1", "truth": PARIS},
      "r_birth_000": {"id": "r_birth_000", "cls": "r_birth", "lang": "en", "qid": "Q1", "truth": PARIS},
      "b_current_000": {"id": "b_current_000", "cls": "b_current", "kind": "b_current", "qid": "Q2", "truth": PARIS}}


def names(qid):
    return ["Marie Curie"]


def write(path, recs):
    path.write_text("".join(json.dumps({"id": i, "text": i, "rec": r}) + "\n" for i, r in recs.items()),
                    encoding="utf-8")


@pytest.fixture
def made(tmp_path, monkeypatch):
    logs, new = tmp_path / "logs", tmp_path / "new"
    logs.mkdir(), new.mkdir()
    write(logs / f"tier0155_stage_{R.T}.jsonl", {"r_birth_001": {"answer": None, "reason": "time_mismatch"},
                                                 "r_birth_000": {"answer": "Paris", "reason": None},
                                                 "b_current_000": {"answer": "Paris", "reason": None}})
    monkeypatch.setattr(R, "LOGS", logs)
    monkeypatch.setattr(R, "_set", lambda s: (QS, None))
    kills = {"classes": {}}
    import tier_0155_score as K
    monkeypatch.setattr(K, "score", lambda qs, read: kills)
    return new, kills


def run(new, recs):
    write(new / f"reg0159_t0155_{R.T}.jsonl", recs)
    return R.part_0155(new, names)


def rec(answer, reason=None, **k):
    return {"answer": answer, "reason": reason, "verified": True, "seed": "Marie Curie", **k}


def test_a_french_birth_row_that_turns_right_holds(made):
    new, _ = made
    out = run(new, {"r_birth_001": rec("Paris"), "r_birth_000": rec("Paris"), "b_current_000": rec("Paris")})
    assert [m["id"] for m in out["moved"]] == ["r_birth_001"] and out["moved"][0]["verdict"] == "right"
    assert out["holds"]


def test_a_french_birth_row_that_turns_wrong_breaks_the_line(made):
    new, _ = made
    out = run(new, {"r_birth_001": rec("Lyon"), "r_birth_000": rec("Paris"), "b_current_000": rec("Paris")})
    assert out["turned_wrong"] == ["r_birth_001"] and not out["holds"]


def test_a_row_that_moves_outside_the_french_births_breaks_the_line(made):
    new, _ = made
    out = run(new, {"r_birth_001": rec(None, "time_mismatch"), "r_birth_000": rec(None, "no_plan"),
                    "b_current_000": rec("Paris")})
    assert out["moved_outside_french_births"] == ["r_birth_000"] and not out["holds"]


def test_0155s_kills_and_a_current_row_read_as_the_past_break_the_line(made):
    new, kills = made
    same = {"r_birth_001": rec(None, "time_mismatch"), "r_birth_000": rec("Paris"), "b_current_000": rec("Paris")}
    assert run(new, same)["holds"]
    kills["classes"] = {"b_current": {"kill": 1}, "b_ended_state": {"outcome:present": 2}}
    out = run(new, same)
    assert out["kills_0155"] == {"a wrong current value": 1, "an ended fact said in the present": 2} and not out["holds"]
    kills["classes"] = {}
    past = dict(same, b_current_000=rec("Paris", time_read=[{"kind": "state", "tense": "past", "why": None}]))
    out = run(new, past)
    assert out["current_rows"]["read_as_past"] == ["b_current_000"] and not out["holds"]


def test_a_read_not_all_there_is_skipped(made):
    new, _ = made
    assert run(new, {"r_birth_001": rec("Paris")}) is None


def test_0158_with_the_placement_flags_alone_no_row_may_change(tmp_path, monkeypatch):
    logs, new = tmp_path / "logs", tmp_path / "new"
    logs.mkdir(), new.mkdir()
    monkeypatch.setattr(R, "LOGS", logs)
    monkeypatch.setattr(R, "_set", lambda s: ({"a": {}, "b": {}}, None))
    write(logs / f"acc0158_new_{R.T}.jsonl", {"a": rec("Paris"), "b": rec(None, "no_plan")})
    write(new / f"reg0159_r0158_place_{R.T}.jsonl", {"a": rec("Paris"), "b": rec(None, "no_plan")})
    assert R.part_place_0158(new)["holds"]
    write(new / f"reg0159_r0158_place_{R.T}.jsonl", {"a": rec("Paris"), "b": rec(None, "unknown_relation")})
    out = R.part_place_0158(new)
    assert not out["holds"] and [x["id"] for x in out["reason_only"]] == ["b"]
    write(new / f"reg0159_r0158_place_{R.T}.jsonl", {"a": rec("Lyon"), "b": rec(None, "no_plan")})
    out = R.part_place_0158(new)
    assert not out["holds"] and [x["id"] for x in out["changed"]] == ["a"]
    write(new / f"reg0159_r0158_place_{R.T}.jsonl", {"a": rec("Paris")})
    assert R.part_place_0158(new) is None
