"""Order 0144 item 5's route count: fact and maths requests sent to talk, by arm and held set, pooled; P's no-route
counted apart; the log without the requests' text."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import route_talk_0144 as R  # noqa: E402

ROWS = [{"item": "facts", "text": "q1", "T": "talk", "P": "facts"},
        {"item": "facts", "text": "q2", "T": "facts", "P": None},
        {"item": "math", "text": "q3", "T": "talk", "P": "talk"},
        {"item": "plans", "text": "q4", "T": "plans", "P": "math"},
        {"item": "talk", "text": "q5", "T": "talk", "P": "talk"}]


def test_the_counts_by_arm_and_set_against_hand_counts():
    g = R.count(ROWS)
    assert g["T"]["facts"] == {"n": 2, "to_talk": 1, "share": 0.5}
    assert g["T"]["maths"] == {"n": 2, "to_talk": 1, "share": 0.5}
    assert g["T"]["facts_and_maths"] == {"n": 4, "to_talk": 2, "share": 0.5}
    assert g["T"]["talk"]["to_talk"] == 1                       # the talk set is reported, never pooled
    assert g["P"]["facts"] == {"n": 2, "to_talk": 0, "share": 0.0, "no_route": 1}
    assert g["P"]["facts_and_maths"]["to_talk"] == 1


def test_an_arm_absent_from_the_rows_is_not_reported(tmp_path):
    rows = [{k: v for k, v in r.items() if k != "P"} for r in ROWS]
    assert list(R.count(rows)) == ["T"]
    p = tmp_path / "rows.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    out = tmp_path / "log.json"
    assert R.main(["--rows", str(p), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "q1" not in text and json.loads(text)["arms"]["T"]["maths"]["to_talk"] == 1
