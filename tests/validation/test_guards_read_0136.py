"""Order 0136's read (`validation/system_eval/guards_read_0136.py`): differences found id by id, each given a cause."""
import json
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation")]

from system_eval import guards_read_0136 as R  # noqa: E402

BURUNDI = {"id": "webq:1746", "question": "where is burundi country?", "verdict": "unmatched", "spoken": True,
           "said": "Burundi was a country of burundi at one point.", "tier": "at_one_point",
           "trace": ["Burundi is the country of Burundi"], "golds": ["Africa"]}
GITEGA = {"id": "webq:1", "verdict": "right", "spoken": True, "said": "Gitega.", "trace": ["Gitega is the capital of Burundi"]}


def _write(folder, bench, rows):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f"c_gather_{bench}.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)


def test_a_self_statement_refused_is_listed_with_its_cause_and_counted(tmp_path):
    _write(tmp_path / "off", "webq", [BURUNDI, GITEGA])
    _write(tmp_path / "on", "webq", [{**BURUNDI, "verdict": "refused", "spoken": False, "said": None, "tier": None},
                                     GITEGA])
    got = R.compare(R.records(str(tmp_path / "off")), R.records(str(tmp_path / "on")), True)["webq"]
    assert got["differ"] == 1 and got["rows"][0]["id"] == "webq:1746" and got["rows"][0]["cause"] == "self"
    assert (got["before"]["self_spoken"], got["after"]["self_spoken"]) == (1, 0)
    assert (got["before"]["hedge"], got["after"]["hedge"]) == (1, 0)
    assert got["new_unmatched"] == []


def test_the_same_records_give_no_difference(tmp_path):
    _write(tmp_path / "a", "nq", [GITEGA])
    _write(tmp_path / "b", "nq", [GITEGA])
    got = R.compare(R.records(str(tmp_path / "a")), R.records(str(tmp_path / "b")), False)["nq"]
    assert got["differ"] == 0 and got["missing"] == []


def test_a_new_unmatched_answer_is_listed(tmp_path):
    _write(tmp_path / "a", "nq", [{**GITEGA, "verdict": "refused", "spoken": False, "said": None}])
    _write(tmp_path / "b", "nq", [{**GITEGA, "verdict": "unmatched", "said": "Bujumbura."}])
    got = R.compare(R.records(str(tmp_path / "a")), R.records(str(tmp_path / "b")), True)["nq"]
    assert got["new_unmatched"] == ["webq:1"] and got["rows"][0]["cause"] == "other"
