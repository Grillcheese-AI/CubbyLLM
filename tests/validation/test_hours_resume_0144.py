"""Order 0144 (Cowork, 2026-12-24 16:48): a session resumed before the run was sized has ``CB_HOURS`` less the hours
earlier sessions trained left, not a fresh budget. On the rented box hours are money.

Two real runs of the trainer at a toy shape: the first stops at the wall limit after one step (unsized, a checkpoint
saved); its checkpoint is given ``train_hours`` equal to the whole budget; the resumed session then sizes the run to
end at once (one more step), where a fresh budget would have sized it to thousands of steps."""
from __future__ import annotations

import glob
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_base_hw_0108 as H  # noqa: E402


def test_a_run_resumed_before_sizing_has_the_budget_less_the_hours_already_trained(tmp_path):
    cache = H._corpus(tmp_path)
    base = dict(CB_NAME="hrs", CB_HIGHWAY="off", CB_STEPS="0", CB_HOURS="5", CB_EVAL="100000", CB_CKPT_MIN="1000")
    first = H._run(tmp_path, cache, **base, CB_WALL_H="0.0000001")
    assert first.returncode == 0, first.stdout[-2000:] + first.stderr[-2000:]
    assert "wall limit" in first.stdout
    saved = [p for p in glob.glob(str(tmp_path / "**" / "hrs*.pt"), recursive=True) if not p.endswith("_final.pt")]
    assert saved
    for p in saved:                                     # the earlier sessions trained the whole budget
        c = torch.load(p, map_location="cpu", weights_only=False)
        assert "train_hours" in c and c["sched"]["sized"] is False
        c["train_hours"] = 5.0
        torch.save(c, p)
        side = json.load(open(p + ".json", encoding="utf-8"))   # the side file vouches for the size
        side["bytes"] = os.path.getsize(p)
        json.dump(side, open(p + ".json", "w", encoding="utf-8"))
    second = H._run(tmp_path, cache, **base, CB_WALL_H="0.02")
    assert second.returncode == 0, second.stdout[-2000:] + second.stderr[-2000:]
    assert "resumed " in second.stdout and "5.0 h trained" in second.stdout
    rows = [json.loads(x) for x in open(tmp_path / "drive" / "hrs_metrics.jsonl", encoding="utf-8")]
    sized = [r for r in rows if r.get("event") == "sized"]
    assert len(sized) == 1
    last = max(r["step"] for r in rows if "loss" in r and "step" in r)
    assert sized[0]["steps"] == last and last <= 60     # sized to end at once; a fresh 5 h would be thousands
    assert "wall limit" not in second.stdout             # it ended on its schedule, not on the wall clock
