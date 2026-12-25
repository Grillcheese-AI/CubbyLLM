"""Order 0157's added line reads the history file beside the read. The host writes the question with its spacing
collapsed, so a set's question with a double space (order 0158's "Andrea Ghilini  (Ghini Malpighi)") must still find
its entries: without them the walked fact is not seen and the line counts an answer with no id."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation")]

import relation_0157_score as S7  # noqa: E402


def test_a_question_with_a_double_space_finds_its_history(tmp_path):
    read = tmp_path / "r.jsonl"
    read.write_text("", encoding="utf-8")
    entry = {"question": "What was the place of birth of Andrea Ghilini (Ghini Malpighi)?", "answer": "Florence"}
    (tmp_path / "r.history.jsonl").write_text(json.dumps(entry) + "\n", encoding="utf-8")
    hist = S7.history(str(read))
    text = "What was the place of birth of Andrea Ghilini  (Ghini Malpighi)?"
    assert S7.entry(hist, text, {"answer": "Florence"}) == entry
    assert S7.entry(hist, "What was the place of birth of someone else?", {"answer": "Florence"}) is None
