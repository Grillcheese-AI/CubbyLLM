"""Order 0182's rulings A and B (Cowork, 2026-12-31 00:47): the probe sets timed once on the resume check's
checkpoint in the rate phase (``validation/time_probe_0182.py``, ``validation/pod/kit_0182_probe.py``), and a long
run's probes planned from those seconds so that all of them, the small set and the full set together, keep 3% of
the wall time; the page shows the generations and says which k."""
from __future__ import annotations

import json
import os
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
sys.path.insert(0, str(ROOT / "validation" / "pod"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import gen_probe_0182 as G  # noqa: E402


def test_the_full_set_goes_to_the_fewest_checkpoints_that_keep_every_probe_under_three_percent():
    p = G.plan(small_s=15, full_s=60, step_s=8, ckpt_min=30)    # small: 15 s a 4,000 s; full: 60 s a 1,800 s
    assert p["every"] == 500 and not p["widened"] and p["full_every"] == 2
    assert p["share_pct"] <= 3.0 and p["fits"]
    no = G.plan(15, 60, 8, 30, k_max=1)                         # the full set at every checkpoint can never fit
    assert not no["fits"] and no["full_every"] is None and "keeps 3%" in no["why"]
    one = 15 / 4000 + 60 / 1800
    assert one / (1 + one) > 0.03                                # every checkpoint: over the line
    assert G.plan(small_s=15, full_s=0, step_s=8, ckpt_min=30)["full_every"] == 1


def test_a_small_set_too_dear_alone_widens_first_then_the_full_set_takes_what_is_left():
    p = G.plan(small_s=30, full_s=60, step_s=1, ckpt_min=30)    # 30 s every 500 s is 6%
    assert p["widened"] and p["every"] == 1000 and p["share_pct"] <= 3.0
    assert p["full_every"] == 36 and abs(p["small_pct"] + p["full_pct"] - p["share_pct"]) < 0.02


def test_the_rate_both_ways_from_the_bench_and_the_seconds():
    import kit_0182_probe as KP
    ctx = types.SimpleNamespace(plan={"base": {"CB_GEN": "500", "CB_CKPT_MIN": "30"},
                                      "fixed": {"CB_TOKENS_PER_STEP": "131072"}})
    out = KP.plan_of(ctx, {"tok_s": 16384.0}, {"small_s": 15, "full_s": 60})
    assert out["step_s"] == 8.0 and out["tok_s_without"] == 16384
    assert out["tok_s_with"] == round(16384 * (1 - out["plan"]["share_pct"] / 100)) < 16384


class Ctx:
    def __init__(self, tmp, plan, named):
        self.plan, self.manifest, self.state = plan, {"named": named}, {}
        self.inputs, self.runs, self.logs = str(tmp / "inputs"), str(tmp / "runs"), str(tmp / "logs")
        for d in (self.inputs, self.runs, self.logs):
            os.makedirs(d, exist_ok=True)

    def path(self, key):
        return os.path.join(self.inputs, self.manifest["named"][key])

    def run_dir(self, arm):
        d = os.path.join(self.runs, arm)
        os.makedirs(d, exist_ok=True)
        return d


def test_the_rate_phase_times_both_sets_on_the_resume_checkpoint_and_the_page_shows_them(tmp_path, monkeypatch):
    import test_base_hw_0108 as H
    import test_gen_probe_0182 as T
    import dash_box
    import kit_0182_probe as KP
    tok = T._tokenizer(tmp_path)
    ctx = Ctx(tmp_path, {"base": {"CB_GEN": "500", "CB_CKPT_MIN": "30", "CB_GEN_SET": G.SET},
                         "fixed": {"CB_TOKENS_PER_STEP": "64"}, "rate": {"resume": {"steps": 10}}},
              {"tokenizer": str(tok), "corpus": "corpus"})              # an absolute name joins to itself
    assert ctx.path("tokenizer") == str(tok)
    run = ctx.run_dir("resume_approved")
    r = H._run(tmp_path, H._corpus(tmp_path), CB_NAME="k0144_resume_approved", CUBBY_SPM=str(tok), CB_DRIVE_DIR=run)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    monkeypatch.setenv("CB_GEN_TOKENS", "4")
    rec = KP.timed(ctx, "approved", {}, {"approved": {"tok_s": 640.0, "micro": 2}})
    assert "failed" not in rec and "skipped" not in rec, (rec, open(os.path.join(ctx.logs, "probe_time.log")).read()[-2000:])
    assert rec["small_n"] == 16 and rec["full_n"] == 69 and rec["small_s"] > 0 and rec["full_s"] > rec["small_s"]
    assert rec["step_s"] == 0.1 and rec["plan"]["share_pct"] <= 3.0 and rec["tok_s_with"] <= rec["tok_s_without"]
    m = dash_box.from_metrics(dash_box.newest_metrics(ctx.runs))
    assert len(m["generations"]) == 16 + 69 and {g["step"] for g in m["generations"]} == {10}
    assert m["probe"]["full_every"] == rec["plan"]["full_every"] and m["probe"]["every"] == rec["plan"]["every"]
    assert m["step"] == 10 and m["loss"]                          # the resume's own training rows are still read


def test_no_tokenizer_or_no_set_is_a_skip_said_in_words(tmp_path):
    import kit_0182_probe as KP
    ctx = Ctx(tmp_path, {"base": {"CB_GEN_SET": G.SET}}, {"corpus": "c"})
    assert "skipped" in KP.timed(ctx, "approved", {}, {})
    ctx = Ctx(tmp_path, {"base": {}}, {"corpus": "c", "tokenizer": "t.json"})
    assert "skipped" in KP.timed(ctx, "approved", {}, {})
