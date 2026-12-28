"""Order 0172: what a person teaches and what the ask loop learns, each in the scope its setting names
(`cubby_serve.learned_scope`). The two-session turns are in test_sessions_shared_0172.py; these pin the parts."""
from __future__ import annotations

import json
import zlib
from collections import OrderedDict
from types import SimpleNamespace

import numpy as np
import pytest

from cubby_serve import learned_scope as S
from cubby_serve.api_sessions import Session
from cubbyllm.reasoning.hippocampus import Hippocampus
from cubbyllm.reasoning.striatum import Striatum
from cubbyllm.worlds.base import FactStore


class Enc:
    """A bag of words on a fixed hash (`hash()` is seeded each process, so a test on it would flake)."""
    def encode(self, text):
        v = np.zeros(64, dtype=np.float32)
        for w in text.split():
            v[zlib.crc32(w.encode()) % 64] += 1.0
        return v


def test_a_fork_holds_every_fact_and_shares_the_encoder_and_its_rows():
    base = FactStore(["berlin is the capital of germany", "paris is the capital of france"], enc=Enc())
    base("capital", 2)                                                   # the stacked matrix, built
    own = S.fork_world(base)
    assert own.enc is base.enc and all(a is b for a, b in zip(own._rows, base._rows))
    assert own.add("quuxville is the capital of fnordovia")
    assert "quuxville is the capital of fnordovia" in own and "quuxville is the capital of fnordovia" not in base
    assert len(base) == 2 and len(base.index._seen) < len(own.index._seen)   # nothing an add changes is shared
    assert own("fnordovia capital", 1)[0][1] == "quuxville is the capital of fnordovia"


def _turn(loop, brain, sid, s, held, write=None):
    with S.scoped(brain, sid, s, held):
        if write:
            loop.hippocampus.write(write, ["capital"], "fnordovia", [write], "quuxville")
            loop.striatum.reward(write, "hippocampus", "certified")
        return len(loop.hippocampus), dict(loop.striatum.n)


def test_the_ask_loops_memory_is_the_owners_own():
    boot = Hippocampus()
    boot.write("what is the capital of germany?", ["capital"], "germany", ["berlin is the capital of germany"],
               "berlin")
    loop = SimpleNamespace(hippocampus=boot, striatum=Striatum())
    brain, held = SimpleNamespace(ask_loop=loop, worlds={}), OrderedDict()
    a, b = Session("ana", None), Session("bo", None)
    assert _turn(loop, brain, "a", a, held, write="what is the capital of fnordovia?") == (2, {"hippocampus|any|what|flat": 1})
    assert _turn(loop, brain, "b", b, held) == (1, {})                   # B's own: the boot memory, none of A's
    assert _turn(loop, brain, "a", a, held) == (2, {"hippocampus|any|what|flat": 1})   # A's own kept it
    assert loop.hippocampus is boot and len(boot) == 1 and not loop.striatum.n     # the boot ones, untouched


def test_with_no_session_nothing_is_swapped():
    loop = SimpleNamespace(hippocampus=Hippocampus(), striatum=Striatum())
    brain = SimpleNamespace(ask_loop=loop, worlds={"facts": FactStore()})
    worlds, held = brain.worlds, OrderedDict()
    with S.scoped(brain, None, None, held):
        assert brain.worlds is worlds and not hasattr(brain, "_own_world")
    assert not held


def test_the_owners_kept_are_the_last_ones(monkeypatch):
    monkeypatch.setattr(S, "MAX_OWNERS", 1)
    brain, held = SimpleNamespace(worlds={"facts": FactStore()}), OrderedDict()
    for sid in ("a", "b", "c"):
        with S.scoped(brain, sid, Session(None, None), held):
            pass
    assert list(held) == [("session", "c")] and set(held[("session", "c")]) == {"outcomes"}   # the last owner


def test_a_setting_is_one_of_the_scopes(monkeypatch):
    monkeypatch.setitem(S.SCOPE, "facts", "everyone")
    with pytest.raises(ValueError):
        S.key("facts", "a", Session("ana", None))


def test_the_owner_is_the_user_signed_in_else_the_session():
    assert S.key("facts", "a", Session("ana", "acme")) == ("user", "ana")        # a company included
    assert S.key("facts", "a", Session(None, None)) == ("session", "a")


def test_the_night_learns_only_from_records_made_outside_a_session(tmp_path, monkeypatch):
    from cubbyllm.reasoning import sleep
    day = tmp_path / "ask_history.jsonl"
    rows = [{"id": "r1", "question": "who founded quuxville?", "verified": True, "answer": "x", "ts": "2026-12-27"},
            {"id": "r2", "question": "who founded fnordtown?", "verified": True, "answer": "y", "ts": "2026-12-27",
             "session": "s1"}]
    day.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert [r.id for r in sleep.load_day(day, S.shared_record)] == ["r1"]
    assert [r.id for r in sleep.load_day(day)] == ["r1", "r2"]                    # no keep: as before
    monkeypatch.setitem(S.SCOPE, "episodes", "shared")
    assert [r.id for r in sleep.load_day(day, S.shared_record)] == ["r1", "r2"]


def test_one_rule_store_a_brain_even_from_two_threads():
    import threading
    from cubby_serve import rule_api
    brain, got, go = SimpleNamespace(), [], threading.Barrier(8)

    def ask():
        go.wait()
        got.append(rule_api.store_of(brain))
    ts = [threading.Thread(target=ask) for _ in range(8)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert len({id(s) for s in got}) == 1


@pytest.mark.parametrize("flag", ["CB_UNIT_SURVIVAL", "CB_SNN_HOMEOSTASIS"])
def test_the_inlets_balance_is_refused_at_boot_with_sessions(monkeypatch, flag):
    for f in S.UNSCOPED:
        monkeypatch.setenv(f, "0")
    monkeypatch.setenv(flag, "1")
    monkeypatch.setenv("CB_API_ROLES", "0")
    S.refuse_unscoped()                                  # without sessions it serves as before
    monkeypatch.setenv("CB_API_ROLES", "1")
    with pytest.raises(SystemExit, match=flag):
        S.refuse_unscoped()
    monkeypatch.setenv(flag, "0")
    S.refuse_unscoped()                                  # sessions with the balance off serve
