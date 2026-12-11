"""Order 0119: paneer.math is a quarantined proposal, vm.math the VM's certification, both only under CB_MATH_HELPER=1."""
from __future__ import annotations

import pytest

pytest.importorskip("sympy")

from cubby_serve import harness as H  # noqa: E402
from cubby_serve.harness_math import install_math_door  # noqa: E402
from cubbyllm.reasoning import math_turn  # noqa: E402
from tests.serve.test_harness import make  # noqa: E402


def test_off_no_calc_no_tools(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_MATH_HELPER", raising=False)
    h, _, reg, _ = make(tmp_path, monkeypatch)
    install_math_door(h)
    assert "paneer.math" not in reg.tools and "calc" not in h.frame_for("task", "g", "t1").allowed


def test_on_the_answer_comes_through_both_tools(tmp_path, monkeypatch):
    from cubbyllm.bridges import cubelang_client as cc
    try:
        cc.CubelangSession().close()
    except Exception as e:                                   # noqa: BLE001
        pytest.skip(f"no VM here: {e}")
    monkeypatch.setenv("CB_MATH_HELPER", "1")
    monkeypatch.setattr(math_turn, "_DOOR", None)
    h, _, reg, _ = make(tmp_path, monkeypatch)
    install_math_door(h)
    frame = h.frame_for("chat", "what is 3/4 + 2/3", "t1")
    assert "calc" in frame.allowed
    H._current.frame = frame
    try:
        rec = math_turn.answer("what is 3/4 + 2/3")
        assert rec["ok"] and rec["answer"] == "17/12" and math_turn.line(rec) == "3/4 + 2/3 = 17/12"
        assert [q["tool"] for q in reg.quarantine.values()] == ["paneer.math"]
        assert math_turn.answer("hello there") is None
        narrowed = h.frame_for("chat", "g", "t2")
        narrowed.allowed.discard("calc")
        H._current.frame = narrowed
        refused = math_turn.answer("what is 1 + 1")
        assert refused["ok"] is False and "calc" in refused["refused"]
    finally:
        H._current.frame = None
