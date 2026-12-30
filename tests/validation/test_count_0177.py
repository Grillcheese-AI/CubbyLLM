"""Order 0177's item 0 (`count_0177`): a talk row's echo, its place among the conversation's talk turns and the
echoes among the 4 talk replies before it; a fresh read is one conversation a row; ask rows are not talk turns."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import count_0177 as C  # noqa: E402


def _lines(pairs) -> list:
    return [json.dumps({"id": f"r{i}", "text": t, "rec": {"kind": k, "reply": r}}) for i, (t, k, r) in enumerate(pairs)]


def test_the_place_and_the_window_count_talk_turns_only():
    pairs = [("Bonne nuit", "chat", "Bonne nuit"),                          # an echo, first
             ("Who wrote Emma?", "task", "Jane Austen."),                    # ask: not a talk turn
             ("I made pancakes this morning.", "chat", "I made pancakes this morning."),
             ("Hi", "chat", "Hello there, how has your day been so far?")]
    rows = C.classify("x.jsonl", _lines(pairs), {"row": "served"}, {}, C.S.unsure_lines())
    assert [r["talk_place"] for r in rows] == [0, 1, 2]
    assert [r["echo"] for r in rows] == [True, True, False]
    assert [r["echoes_in_window"] for r in rows] == [None, 1, 2]
    assert [r["after_echo"] for r in rows] == [None, True, True]
    fresh = C.classify("x.jsonl", _lines(pairs), {"row": "served", "fresh": True}, {}, C.S.unsure_lines())
    assert [r["talk_place"] for r in fresh] == [0, 0, 0] and all(r["echoes_in_window"] is None for r in fresh)


def test_the_set_gives_the_language_and_the_class():
    lines = _lines([("Salut", "chat", "Salut")])
    sets = {"S": {"r0": {"id": "r0", "text": "Salut", "lang": "fr", "cls": "talk_hi_fr"}}}
    (r,) = C.classify("x.jsonl", lines, {"set_sha256": "S"}, sets, C.S.unsure_lines())
    assert (r["lang"], r["lang_by"], r["cls"], r["kind"]) == ("fr", "set", "talk_hi_fr", "short echo")
