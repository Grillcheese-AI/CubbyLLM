"""Order 0146's arm B block in the kit (``validation/pod/kit_0146_facts.py``): it runs only on its go, on item 3's
folder rebuilt for arm B, when the ceiling leaves its minutes after the reserve, and with arm U's λ known; otherwise it
is skipped in words and the state says why. The whole session with it is ``test_kit_0144``'s smoke."""
from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace

import pytest

POD = pathlib.Path(__file__).resolve().parents[2] / "validation" / "pod"
sys.path[:0] = [str(POD), str(POD.parent)]
import kit_0146_facts as KF  # noqa: E402


class _Remote:
    def put(self, *a):
        pass


def _ctx(tmp_path, left_h=2.0, rebuilt=True, state=None):
    folder = tmp_path / "qfhrr"
    folder.mkdir(exist_ok=True)
    if rebuilt:
        (folder / "entities.qfhrr.prop.u8").write_bytes(b"\xff")
    clock = SimpleNamespace(left_h=lambda: left_h, tick=lambda: None)
    return SimpleNamespace(manifest={"named": {"qfhrr_targets": "qfhrr"}}, path=lambda k: str(folder), clock=clock,
                           state=state if state is not None else {}, remote=_Remote(), work=str(tmp_path),
                           plan={"qfhrr_0146_b": KF.smoke_block() | {"minutes": 45}})


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(KF, "write_state", lambda *a: None)
    monkeypatch.setattr(KF.P, "say", lambda ctx, msg: None)


def test_the_block_waits_for_its_go_and_for_item_3_rebuilt_for_arm_b(tmp_path):
    ctx = _ctx(tmp_path)
    assert KF.why_not(ctx, None) == "the plan has no qfhrr_0146_b block"
    assert "no go" in KF.why_not(ctx, {**ctx.plan["qfhrr_0146_b"], "go": None})
    assert KF.why_not(ctx, ctx.plan["qfhrr_0146_b"]) is None
    (tmp_path / "old").mkdir()
    old = _ctx(tmp_path / "old", rebuilt=False)
    assert "isn't rebuilt for arm B" in KF.why_not(old, old.plan["qfhrr_0146_b"])
    ctx.plan["qfhrr_0146_b"]["go"] = None
    assert KF.facts(ctx) is True and "no go" in ctx.state["facts"]["skipped"]


def test_the_block_starts_only_when_the_ceiling_leaves_its_minutes_after_the_reserve(tmp_path):
    ctx = _ctx(tmp_path, left_h=0.7)                                    # 42 minutes, the block needs 45
    assert KF.facts(ctx) is True and "a later session" in ctx.state["facts"]["skipped"]


def test_lambda_is_the_qfhrr_phases_and_a_run_asking_for_it_without_one_skips_the_block(tmp_path):
    settings = {"CB_STEPS": "6", "CB_MICRO": "2"}
    ctx = _ctx(tmp_path, state={"qfhrr": {"settings": settings}})
    assert KF.setup(ctx, ctx.plan["qfhrr_0146_b"]) is None
    assert KF.facts(ctx) is True and "arm U's λ" in ctx.state["facts"]["skipped"]
    ctx = _ctx(tmp_path, state={"qfhrr": {"settings": settings, "lambda_u": {"value": 0.1, "why": "the better"}}})
    q = KF.setup(ctx, ctx.plan["qfhrr_0146_b"])
    assert q["settings"] == settings and q["lambda_u"]["value"] == 0.1
    named = {**ctx.plan["qfhrr_0146_b"], "runs": [{"name": "q_b_s0", "env": {"CB_QFHRR_HEAD": "B",
                                                                             "CB_QFHRR_LAMBDA": "0.1"}}]}
    later = _ctx(tmp_path, state={"qfhrr": {"settings": settings}})      # a later session's plan names its λ
    assert KF.setup(later, named)["settings"] == settings
