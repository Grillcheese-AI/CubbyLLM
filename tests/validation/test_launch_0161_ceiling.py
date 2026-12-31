"""Order 0161's kill line, offline: no GPU box while the plan has no ceiling. Code M pinned it on the repo's plan,
whose ceiling was null on 2026-12-25; the repo's plan holds a ceiling since ruling 2 ($10 tonight), so the refusal
is pinned here on a made plan, the repo's own with its ceiling taken out (Cowork, 2026-12-30 22:53)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import test_launch_0161 as T  # noqa: E402  (its helpers: the made template, the stubbed AWS, `up`)

L, BLOCKS = T.L, T.BLOCKS
CODE = ["0144-s1/code/code-abcdef012345.tar.gz", "0144-s1/code/code-abcdef012345.tar.gz.sha256"]


def test_the_gpu_block_is_refused_while_its_plan_has_no_ceiling():
    block = BLOCKS["blocks"]["rate"]
    plan = dict(L.load_plan(block), session_ceiling_usd=None)
    assert BLOCKS["templates"][block["template"]]["type"] == "g7e.2xlarge"
    bad = L.refusals("rate", "rate", None, BLOCKS, plan, T.template(InstanceType="g7e.2xlarge"), [], "abcdef012345")
    assert len(bad) == 1 and "no session_ceiling_usd" in bad[0]


def test_up_starts_no_gpu_box_while_its_plan_has_no_ceiling(monkeypatch):
    real = L.load_plan
    monkeypatch.setattr(L, "load_plan", lambda block, *a, **k: dict(real(block, *a, **k), session_ceiling_usd=None))
    aws = T.FakeAws(tpl=T.template(InstanceType="g7e.2xlarge"), keys=CODE)
    code, said = T.up(aws, block="rate", until="rate")
    assert not [c for c in aws.calls if c[0] == "launch"], said
    assert code == 2 and "refused, nothing is started" in said and "no session_ceiling_usd" in said


def test_the_repo_s_plan_holds_the_first_session_s_ceiling():
    """Ruling 6 (Nick, 2026-12-31): $10 for tonight's g7e box, the rate alone, 2.97 hours at the plan's price (it
    was ruling 2's $40); the ceiling is then no refusal. The go itself is Cowork's, once the CPU boxes are read."""
    block = BLOCKS["blocks"]["rate"]
    plan = L.load_plan(block)
    assert plan["session_ceiling_usd"] == 10 and round(L.ceiling_hours(plan), 2) == 2.97
    assert L.refusals("rate", "rate", None, BLOCKS, plan, T.template(InstanceType="g7e.2xlarge"), [], "abcdef012345") == []
