"""Order 0092, step 3 (CB_WARM_BOOT): each seat's emit once at boot. Off, nothing runs; on, the programs seat gets a
question and the talk seat a one-fact paraphrase, straight on the seats (the emitter's call counts stay at zero);
a seat that fails to warm is logged and the boot goes on."""
from __future__ import annotations

from types import SimpleNamespace

from cubby_serve import warm
from cubbyllm.emit.talk import ContextualEmitter


class Seat:
    def __init__(self, fail=False):
        self.calls, self.fail = [], fail

    def emit(self, prompt, **kw):
        if self.fail:
            raise RuntimeError("no card")
        self.calls.append((prompt, kw))
        return "ok"


def test_off_nothing_runs(monkeypatch):
    monkeypatch.delenv("CB_WARM_BOOT", raising=False)
    p, t = Seat(), Seat()
    brain = SimpleNamespace(emitter=ContextualEmitter({"programs": p, "talk": t}))
    assert warm.warm_boot(brain, log=lambda m: None) is None and not p.calls and not t.calls


def test_on_each_seat_runs_once_and_the_emitters_counts_stay(monkeypatch):
    monkeypatch.setenv("CB_WARM_BOOT", "1")
    p, t, lines = Seat(), Seat(), []
    em = ContextualEmitter({"programs": p, "talk": t})
    took = warm.warm_boot(SimpleNamespace(emitter=em), log=lines.append)
    assert set(took) == {"programs", "talk"} and len(p.calls) == 1 and len(t.calls) == 1
    assert p.calls[0][0] == warm.QUESTION and t.calls[0][1]["context"]["role"] == "talk"
    assert em.calls == {"programs": 0, "talk": 0} and lines and "warm boot" in lines[0]


def test_a_seat_that_cannot_warm_is_logged_and_the_others_warm(monkeypatch):
    monkeypatch.setenv("CB_WARM_BOOT", "1")
    lines = []
    took = warm.warm_boot(SimpleNamespace(emitter=ContextualEmitter({"programs": Seat(), "talk": Seat(fail=True)})),
                          log=lines.append)
    assert took == {"programs": took["programs"]} and any("did not warm" in m for m in lines)


def test_the_boots_steps_are_logged_only_with_the_stage_times(monkeypatch):
    import time
    monkeypatch.setenv("CB_WARM_BOOT", "1")
    t0 = time.perf_counter()
    marks = [("start", t0), ("the build", t0 + 2.0), ("the ask loop", t0 + 3.0)]
    brain, lines = SimpleNamespace(emitter=ContextualEmitter({"programs": Seat()})), []
    monkeypatch.delenv("CB_STAGE_TIMES", raising=False)
    warm.warm_boot(brain, log=lines.append, marks=marks)
    assert not any(m.startswith("boot steps") for m in lines)
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    warm.warm_boot(brain, log=lines.append, marks=marks)
    got = [m for m in lines if m.startswith("boot steps")]
    assert got and "the build 2.0 s, the ask loop 1.0 s, the rest" in got[0] and "the warm-up" in got[0]
    assert brain.boot_steps["the build"] == 2.0 and set(brain.boot_steps) >= {"the rest", "the warm-up", "in all"}
