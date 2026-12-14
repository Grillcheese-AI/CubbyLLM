"""Order 0132: the server's downtime. Off, nothing is mounted; on, a napper practises over today's history only, a
touch reaches it, and the night is sleep.py's cycle over the history and the practice log."""
from __future__ import annotations

import json
import types

from cubby_serve import naps_mount as M


def write(path, rows, junk=False):
    tail = "not json, " + '"ts": "2026-12-11 x\n' if junk else ""
    path.write_text("".join(json.dumps(r) + "\n" for r in rows) + tail, encoding="utf-8")


def test_today_reads_only_the_days_records(tmp_path):
    h = tmp_path / "ask_history.jsonl"
    write(h, [{"ts": "2026-12-10T23:59:59", "question": "old?"}, {"ts": "2026-12-11T08:00:00", "question": "new?"}],
          junk=True)                                     # a broken line of the day is skipped
    assert [r["question"] for r in M.today(h, "2026-12-11")] == ["new?"]
    assert M.today(tmp_path / "missing.jsonl") == []


def test_off_nothing_is_mounted_and_touch_is_harmless(monkeypatch):
    monkeypatch.delenv("CB_NAPS", raising=False)
    brain = types.SimpleNamespace(ask_loop=object())
    assert M.mount(brain, types.SimpleNamespace(history="h.jsonl"), log=lambda m: None) is None
    assert not hasattr(brain, "napper")
    M.touch(brain)


def test_on_it_practises_today_and_the_night_sleeps_over_the_history(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_NAPS", "1")
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(tmp_path / "card.lock"))
    monkeypatch.delenv("CB_NIGHT_AT", raising=False)
    from cubbyllm.reasoning import naps
    monkeypatch.setattr(naps.Napper, "start", lambda self: self)            # polled by hand here, not by its thread
    h = tmp_path / "ask_history.jsonl"
    import time
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    write(h, [{"ts": now, "id": "a", "question": "Who is X?", "verified": False, "answer": None},
              {"ts": "2001-01-01T00:00:00", "id": "b", "question": "Who is Y?", "verified": False, "answer": None}])
    asked = []

    class Loop:
        emitter, max_new = object(), 96
        history, history_path, calls = [], None, {}

        def ask(self, q):
            asked.append(q)
            return {"verified": False, "answer": None, "reason": "no_plan"}
    brain = types.SimpleNamespace(ask_loop=Loop(), emitter=object())
    args = types.SimpleNamespace(history=str(h), learned=str(tmp_path / "sleep" / "learned_facts.jsonl"))
    said = []
    n = M.mount(brain, args, log=said.append)
    try:
        assert n is brain.napper and "naps ON" in said[0] and "the night off" in said[0]
        n.idle = 0.0
        assert n.poll() == "nap" and asked == ["Who is X?"]               # today's only
        M.touch(brain)
        assert n.turns == 1
        rep = n.night()
        assert rep["records"] == 2 and (tmp_path / "sleep" / "nights").is_dir()
    finally:
        n.halt()
