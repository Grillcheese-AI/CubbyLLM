"""Order 0105 step 2.1: a pool replayed without drafting writes each turn's exact seat input, the history holds the
pool's spoken replies, and the bare shape loses only the Mood:, Shade: and They seem: lines."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    sys.path.insert(0, str(p))

from validation.sft import dump_0105 as D  # noqa: E402
from validation.sft import served_0104 as V  # noqa: E402


class Fake:
    last = {}

    def emit(self, prompt, max_new_tokens=24, system=None, context=None, **kw):
        return "joy — trust"

    def emit_samples(self, *a, **k):
        raise AssertionError("the dump draws no draft")


POOL = {"id": "d01", "lang": "en", "turns": [
    {"user": "what do you like?", "facts": [], "route": "chat", "reply": "Mornings are lovely, and quiet ones most."},
    {"user": "thanks", "facts": [], "route": "chat", "reply": "You're welcome!"}]}


def test_the_replay_writes_the_seat_input_and_keeps_the_pools_replies(monkeypatch):
    for k, v in V.flags("rows").items():
        monkeypatch.setenv(k, v)
    rows = D.replay(Fake(), POOL)
    assert [r["n"] for r in rows] == [1, 2] and all(r["text"] for r in rows)
    assert "what do you like?" in rows[0]["text"] and "thanks" in rows[1]["text"]
    assert "Mornings are lovely, and quiet ones most." in rows[1]["text"]       # turn 2 sees the pool's reply


def test_the_bare_shape_drops_three_lines_only():
    text = "Facts: none\nMood: calm\nShade: warm\nThey seem: joy\nUser: hi\nCubby:"
    assert D.bare(text) == "Facts: none\nUser: hi\nCubby:"


def test_the_counts():
    rows = [{"text": "a " * 600, "diverged": False}, {"text": "b", "diverged": True}, {"text": None, "diverged": False}]
    c = D.counts(rows, lambda s: s.split())
    assert (c["prompts"], c["over_512"], c["longest"], c["no_draw"], c["diverged"]) == (2, 1, 600, 1, 1)
