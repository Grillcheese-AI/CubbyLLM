"""Order 0132 step 1b: the warm-up at boot (``CB_NAP_WARMUP=1``). Off, the mount never calls it. On, it runs the
programs seat's k-row sampled decode once, before the napper starts. It leaves the sampler stream and the trunk's
step counts as they were, and it writes nothing."""
from __future__ import annotations

import collections
import json
import types

from cubby_serve import naps_mount as M
from cubbyllm.ops import grilly_seats as ops
from cubbyllm.reasoning import nap_warmup as W
from cubbyllm.reasoning import naps


class Native:
    """grilly2's native generator as ``rng_kept`` sees it: a state pair, moved by each draw."""

    def __init__(self):
        self.pair = (67280421310721, 0)

    def get_state_pair(self):
        return self.pair

    def set_state_pair(self, pair):
        self.pair = tuple(pair)

    def draw(self):
        self.pair = (self.pair[0], self.pair[1] + 1)


def fake_grilly(native):
    return types.SimpleNamespace(random=types.SimpleNamespace(default_generator=types.SimpleNamespace(_g=native)))


class Seat:
    """The programs seat: ``emit_samples`` draws from the stream and counts its steps, as the trunk does."""

    def __init__(self, native, order):
        self.native, self.order = native, order
        self.trunk = types.SimpleNamespace(steps=collections.Counter({"programs|route 5": 7}))
        self.calls = []

    def emit_samples(self, prompt, n, max_new_tokens=96):
        self.calls.append((prompt, n, max_new_tokens))
        self.order.append("warm-up")
        for _ in range(n * max_new_tokens):
            self.native.draw()
        self.trunk.steps["programs|full head: sampled"] += n * max_new_tokens
        return ["(program)"] * n


def test_the_warm_up_sets_the_stream_and_the_counts_back(monkeypatch):
    native = Native()
    monkeypatch.setattr(ops, "grilly", lambda: fake_grilly(native))
    seat = Seat(native, [])
    emitter = types.SimpleNamespace(adapters={"programs": seat})
    got = W.run(emitter)
    assert seat.calls == [(W.PROMPT, 32, W.TOKENS)]                        # practice's K rows, a few tokens
    assert got["rows"] == 32 and got["tokens"] == W.TOKENS and got["s"] >= 0
    assert native.pair == (67280421310721, 0)                              # the draws a turn takes are unmoved
    assert seat.trunk.steps == collections.Counter({"programs|route 5": 7})


def test_the_stream_comes_back_even_when_the_decode_raises(monkeypatch):
    native = Native()
    monkeypatch.setattr(ops, "grilly", lambda: fake_grilly(native))
    try:
        with ops.rng_kept():
            native.draw()
            raise RuntimeError("the card")
    except RuntimeError:
        pass
    assert native.pair == (67280421310721, 0)


def test_a_seat_that_does_not_sample_gets_no_warm_up():
    assert W.run(types.SimpleNamespace(adapters={})) is None                # emitter itself, no emit_samples


def mount(tmp_path, monkeypatch, flag):
    monkeypatch.setenv("CB_NAPS", "1")
    monkeypatch.delenv("CB_NIGHT_AT", raising=False)
    if flag is None:
        monkeypatch.delenv("CB_NAP_WARMUP", raising=False)
    else:
        monkeypatch.setenv("CB_NAP_WARMUP", flag)
    native, order = Native(), []
    monkeypatch.setattr(ops, "grilly", lambda: fake_grilly(native))
    monkeypatch.setattr(naps.Napper, "start", lambda self: order.append("napper") or self)
    seat = Seat(native, order)
    h = tmp_path / "ask_history.jsonl"
    h.write_text(json.dumps({"ts": "2001-01-01T00:00:00", "question": "Who?"}) + "\n", encoding="utf-8")
    loop = types.SimpleNamespace(emitter=types.SimpleNamespace(adapters={"programs": seat}), max_new=96)
    brain = types.SimpleNamespace(ask_loop=loop, emitter=loop.emitter)
    said = []
    M.mount(brain, types.SimpleNamespace(history=str(h), learned=None), log=said.append)
    return order, said, native, sorted(p.name for p in tmp_path.iterdir())


def test_off_the_mount_never_warms_up(tmp_path, monkeypatch):
    for flag in (None, "0"):
        order, said, native, files = mount(tmp_path, monkeypatch, flag)
        assert order == ["napper"] and not any("warm-up" in m for m in said)
        assert native.pair == (67280421310721, 0) and files == ["ask_history.jsonl"]


def test_on_it_warms_up_once_before_the_napper_and_writes_nothing(tmp_path, monkeypatch):
    order, said, native, files = mount(tmp_path, monkeypatch, "1")
    assert order == ["warm-up", "napper"]
    assert any(m.startswith("naps: warm-up at boot, 32 rows x 4 tokens") for m in said)
    assert native.pair == (67280421310721, 0) and files == ["ask_history.jsonl"]
