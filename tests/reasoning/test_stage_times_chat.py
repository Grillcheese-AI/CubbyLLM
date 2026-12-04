"""Order 0092, step 5: a chat turn's stage times (CB_STAGE_TIMES=1). Off, the turn's record has no `times` and
nothing is wrapped; on, the same reply, with the mood, the route, the candidates and the VM's say timed, and a
seat's decode with its first token (grilly2's streamer, handed in only while a clock runs)."""
from __future__ import annotations

from cubbyllm.brain import CubbyBrain
from cubbyllm.reasoning import stage_times as S


class Talk:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Hello! It is good to talk with you."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return [self.emit(prompt)] * n


def brain():
    return CubbyBrain(Talk(), lambda q, k=3: [(0.0, "berlin is the capital of germany")],
                      ["berlin is the capital of germany"], route_tau=0.9)


def test_off_the_turn_has_no_times(monkeypatch):
    monkeypatch.delenv("CB_STAGE_TIMES", raising=False)
    b = brain()
    rec = b.turn("hi there, how are you today?")
    assert "times" not in rec and not getattr(b, "_stage_times_chat", False)


def test_on_the_same_reply_and_the_turns_stages(monkeypatch):
    monkeypatch.delenv("CB_STAGE_TIMES", raising=False)
    off = brain().turn("hi there, how are you today?")
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    rec = brain().turn("hi there, how are you today?")
    assert rec["reply"] == off["reply"] and rec["route"]["cortex"] == off["route"]["cortex"]
    t = rec["times"]
    assert {"mood", "route", "total", "unaccounted"} <= set(t) and t["unaccounted"]["s"] >= 0
    if rec["route"]["cortex"] == "talk":
        assert {"candidates", "prompt", "guards"} <= set(t)        # "mediate" only when the brain mediates chat


class Trunk:
    adapter_dirs = {"talk": "x"}

    def __init__(self):
        self.kw = []

    def generate(self, role, rows, max_new_tokens, **kw):
        self.kw.append(kw)
        s = kw.get("streamer")
        if s is not None:
            s.put(rows)
            s.put([1])
            s.end()
        return [[1, 2, 3] for _ in rows]


class Seat:
    def __init__(self, trunk):
        self.trunk = trunk


def test_a_decode_gets_its_first_token_only_while_a_clock_runs(monkeypatch):
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    tr = Trunk()
    S._decodes(Seat(tr))
    tr.generate("talk", [[5, 6]], 8)
    assert "streamer" not in tr.kw[-1]                   # no clock: the call as before
    with S.clock(None) as t:
        tr.generate("talk", [[5, 6]] * 4, 8, temperature=0.7)
    assert "streamer" in tr.kw[-1] and t["decode:talk"]["tokens"] == 12 and t["decode:talk"]["rows"] == 4
    assert t["first token:talk"]["n"] == 1 and t["first token:talk"]["s"] <= t["decode:talk"]["s"]
