"""Order 0108: the base on the highway block, in ``validation/train_base.py``.

Pinned: the three flags off (``CB_HIGHWAY``, ``CB_CONV``, ``CB_OUT_GATE``) leave today's meta exactly (the keys absent)
and build the same weights at the same seed; the order's block (both, conv 4, silu) keeps today's shape within 1% of its
parameters; the fixed-steps schedule gives, at every step today's two runs logged, the learning rate they logged; a
ten-step run on the order's block trains, logs its comparison with a
reference at each evaluation, ends with a final checkpoint that ``load_base`` reloads into the highway model, tensor for tensor, and
``export_base`` writes with its gate tensors; the stop rule stops a run, and a stopped run does not resume.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np
import pytest
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATION = os.path.join(ROOT, "validation")
LOGS = os.path.join(VALIDATION, "logs")
if VALIDATION not in sys.path:
    sys.path.insert(0, VALIDATION)

# base450m_cont's meta, as its export records it (config.json "source.meta"; the run 2 log's config line agrees)
TODAY = {"kind": "cubby_base", "D": 1024, "L": 32, "heads": 4, "window": 512, "attn_every": 3, "ctx": 32, "slots": 8,
         "gen_basis": 16, "gen_rank": 8, "vocab": 128000, "vocab_real": 127996, "mem_every": 0, "tied": False,
         "causal_ctx": True}
TINY_META = dict(TODAY, D=16, L=5, heads=2, window=4, ctx=6, slots=3, gen_basis=3, gen_rank=2, vocab=128, vocab_real=40)


def _tb():
    import train_base
    return train_base


BLOCK = {"highway": "both", "conv": 4, "out_gate": "silu"}                 # the order's runs


def test_off_leaves_todays_meta_and_the_block_adds_its_keys(monkeypatch):
    tb = _tb()
    assert (tb.HIGHWAY, tb.CONV, tb.OUT_GATE) == ("off", 0, "off")
    assert tb.arch_meta(127996, 128000) == TODAY
    monkeypatch.setattr(tb, "HIGHWAY", "both")
    monkeypatch.setattr(tb, "CONV", 4)
    monkeypatch.setattr(tb, "OUT_GATE", "silu")
    assert tb.arch_meta(127996, 128000) == dict(TODAY, **BLOCK)


def test_off_builds_the_same_weights_at_the_same_seed():
    tb = _tb()
    a = tb.build_model(TINY_META, torch.device("cpu"), 0)
    b = tb.build_model(dict(TINY_META, highway="off"), torch.device("cpu"), 0)
    pa, pb = tb.params_of(a), tb.params_of(b)
    assert len(pa) == len(pb) and all(torch.equal(x, y) for x, y in zip(pa, pb))


@pytest.mark.parametrize("block", [{"highway": "mixer"}, BLOCK, {"highway": "mixer", "conv": 4, "out_gate": "silu"},
                                   {"highway": "off", "conv": 4, "out_gate": "silu"}])     # the run, the three arms
def test_the_block_keeps_todays_size_within_one_percent(block):
    tb = _tb()
    n = {}
    for name, meta in (("off", TODAY), ("on", dict(TODAY, **block))):
        with torch.device("meta"):
            m = tb.build_model(meta, torch.device("meta"))
        n[name] = sum(p.numel() for p in tb.params_of(m))
    assert abs(n["off"] / 576.2e6 - 1) < 1e-3                       # the log's "params 576.2M"
    assert abs(n["on"] / n["off"] - 1) < 0.01


@pytest.mark.parametrize("name,steps,peak", [("base450m_metrics.jsonl", 21103, 6e-4),
                                             ("base450m_cont_metrics.jsonl", 24414, 3e-4)])
def test_fixed_steps_give_todays_learning_rate_at_every_logged_step(name, steps, peak):
    tb = _tb()
    sched = {"warmup": 300, "steps": steps, "decay_start": int(steps * (1 - 0.2))}
    rows = []
    for line in open(os.path.join(LOGS, name), encoding="utf-8"):
        r = json.loads(line)
        if r.get("step") == 1 and "loss" in r:
            rows = []                                                 # a session that started over
        if "lr" in r:
            rows.append(r)
    assert len(rows) > 2000 and steps - 10 < rows[-1]["step"] <= steps         # logged every 10th step
    for r in rows:
        assert tb.lr_at(r["step"], sched, peak) == pytest.approx(r["lr"], rel=1e-9, abs=1e-15), r["step"]


def _corpus(tmp):
    rng = np.random.default_rng(0)
    d = tmp / "cache"
    d.mkdir()
    for n in ("books", "wikipedia"):
        rng.integers(1, 40, 20000, dtype=np.uint32).tofile(d / f"{n}.u32")
    return d


def _run(tmp, cache, **extra):
    env = dict(os.environ, CB_D="16", CB_L="5", CB_HEADS="2", CB_WINDOW="4", CB_ATTN_EVERY="3", CB_CTX="6",
               CB_SLOTS="3", CB_GEN_BASIS="3", CB_GEN_RANK="2", CB_VOCAB="40", CB_S="16", CB_MICRO="2",
               CB_TOKENS_PER_STEP="64", CB_STEPS="10", CB_EVAL="4", CB_GEN="0", CB_NO_FLEX="1", CB_CKPT_MIN="1000",
               CB_WARMUP="3", CB_LOG="1", CB_VAL_TOKENS="200", CB_WALL_H="10000", CB_STABLE_END="0",
               CB_DECAY_FRAC="0.2", CB_SEED="0", CB_LR="1e-3", CB_COMPILE="0", CB_EVAL_WINDOWS="2",
               CB_CORPUS=str(cache), CB_LOCAL_DIR=str(tmp / "local"), CB_DRIVE_DIR=str(tmp / "drive"),
               CB_HIGHWAY="both", CB_CONV="4", CB_OUT_GATE="silu", CUBBY_SPM="", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
    env.update(extra)                                                 # an arm's flags replace the block's
    os.makedirs(tmp / "drive", exist_ok=True)
    return subprocess.run([sys.executable, os.path.join(VALIDATION, "train_base.py")], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=600)


def _reference(tmp, mix):
    p = tmp / "ref.jsonl"
    p.write_text("".join(json.dumps({"step": s, "val": {"_mix": mix, "_copy": 3.0}}) + "\n" for s in (2, 4, 8)))
    return p


def test_a_ten_step_highway_run_compares_saves_reloads_and_exports(tmp_path):
    tb = _tb()
    import export_base
    from cubbyllm.model.backbone import highway
    r = _run(tmp_path, _corpus(tmp_path), CB_NAME="hw", CB_COMPARE=str(_reference(tmp_path, 9.0)))
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "scan: the torch log-domain scan" in r.stdout and "highway both conv 4 out_gate silu" in r.stdout
    assert "cache manifest " in r.stdout and "[ref] step 4  today's mix 9.0000" in r.stdout
    recs = [json.loads(x) for x in open(tmp_path / "drive" / "hw_metrics.jsonl", encoding="utf-8")]
    sched = {"warmup": 3, "steps": 10, "decay_start": 8}
    lrs = {x["step"]: x["lr"] for x in recs if "lr" in x}
    assert sorted(lrs) == list(range(1, 11))
    assert all(lrs[s] == pytest.approx(tb.lr_at(s, sched, 1e-3)) for s in lrs)
    comp = {x["step"]: x["compare"] for x in recs if "compare" in x}
    assert sorted(comp) == [4, 8, 10] and comp[10]["ref_step"] == 8
    final = tmp_path / "drive" / "hw_final.pt"
    ck = torch.load(final, map_location="cpu", weights_only=False)
    assert {k: ck["meta"][k] for k in BLOCK} == BLOCK and ck["step"] == 10
    a = tb.load_base(str(final))                                      # rebuilt from the meta: the highway layers
    pa = tb.params_of(a)
    assert len(pa) == len(ck["params"]) and all(torch.equal(p, q) for p, q in zip(pa, ck["params"]))
    assert type(a.backbone.mix[1]).__name__ == "HighwayMixer"
    named, cfg = export_base.named_tensors(a), export_base.grilly_config(ck["meta"], a)
    assert {k: cfg[k] for k in BLOCK} == BLOCK and cfg["ffn_hidden_mingru"] == highway.ffn_hidden(16, "both", 2, "silu")
    gated = [i for i in range(5) if not a.backbone.is_attn[i]]
    for i in gated:
        pre = f"model.layers.{i}."
        assert torch.equal(named[pre + "mixer.highway.weight"], a.backbone.mix[i].proj.weight)
        assert named[pre + "mixer.highway.weight"].shape == (5 * 16, 16)
        assert torch.equal(named[pre + "mixer.conv.weight"], a.backbone.mix[i].conv)
        assert torch.equal(named[pre + "ffn.highway_gate.weight"], a.backbone.ffn[i].gate.weight)
        assert pre + "mixer_norm.weight" not in named and pre + "ffn_norm.weight" not in named
    assert "model.layers.0.mixer_norm.weight" in named and "model.layers.0.mixer.qkv.weight" in named


def test_the_stop_rule_stops_the_run_and_it_does_not_resume(tmp_path):
    cache = _corpus(tmp_path)
    ref = _reference(tmp_path, -100.0)                                # any loss is far above it
    r = _run(tmp_path, cache, CB_NAME="st", CB_COMPARE=str(ref), CB_STOP_AT="4", CB_STOP_MARGIN="0.05")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "stop rule: at step 4" in r.stdout and not (tmp_path / "drive" / "st_final.pt").exists()
    assert json.load(open(tmp_path / "drive" / "st_stopped.json"))["step"] == 4
    again = _run(tmp_path, cache, CB_NAME="st", CB_COMPARE=str(ref), CB_STOP_AT="4", CB_STOP_MARGIN="0.05")
    assert again.returncode != 0 and "does not resume" in again.stdout + again.stderr


def test_the_reference_reads_the_last_session_and_checks_once():
    from base_compare import Reference
    ref = Reference(os.path.join(LOGS, "base450m_cont_metrics.jsonl"), stop_at=8000, margin=0.05)
    assert 25 not in ref.steps and ref.steps[0] == 250 and ref.at(24414)[1]["_mix"] == pytest.approx(2.2265, abs=1e-4)
    today = Reference(os.path.join(LOGS, "base450m_metrics.jsonl"), stop_at=8000, margin=0.05)
    m = today.at(8000)[1]["_mix"]
    assert today.stop(7750, today.compare(7750, {"_mix": m + 1})) is None          # before the step: no check
    assert today.stop(8000, today.compare(8000, {"_mix": m + 0.04})) is None       # within the line
    assert today.stop(8250, today.compare(8250, {"_mix": m + 1})) is None          # checked once
    late = Reference(os.path.join(LOGS, "base450m_metrics.jsonl"), stop_at=8000, margin=0.05, start=8100)
    assert late.stop(8250, late.compare(8250, {"_mix": m + 1})) is None            # resumed past it: checked already
    fresh = Reference(os.path.join(LOGS, "base450m_metrics.jsonl"), stop_at=8000, margin=0.05)
    assert "stop rule" in fresh.stop(8000, fresh.compare(8000, {"_mix": m + 0.06}))


ARM3 = {"conv": 4, "out_gate": "silu"}                                   # with CB_HIGHWAY off: the order's arm 3


def test_arm3_adds_its_two_keys_and_no_highway_key(monkeypatch):
    tb = _tb()
    monkeypatch.setattr(tb, "CONV", 4)
    monkeypatch.setattr(tb, "OUT_GATE", "silu")
    assert tb.arch_meta(127996, 128000) == dict(TODAY, **ARM3)


def test_an_arm_halts_at_its_step_saves_a_slot_and_a_rerun_does_nothing(tmp_path):
    tb = _tb()
    import export_base
    cache, ref = _corpus(tmp_path), _reference(tmp_path, 9.0)
    arm = dict(CB_NAME="arm3", CB_HIGHWAY="off", CB_HALT_AT="6", CB_HALT_GN_FROM="2", CB_COMPARE=str(ref))
    r = _run(tmp_path, cache, **arm)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "highway off conv 4 out_gate silu" in r.stdout and "halt at step 6" in r.stdout
    drive = tmp_path / "drive"
    h = json.load(open(drive / "arm3_halted.json"))
    recs = [json.loads(x) for x in open(drive / "arm3_metrics.jsonl", encoding="utf-8")]
    gn = [x["gnorm"] for x in recs if "gnorm" in x and 2 <= x["step"] <= 6]
    assert h["step"] == 6 and h["gnorm_n"] == 5 and h["gnorm_median"] == pytest.approx(float(np.median(gn)))
    assert h["mix"] == [x for x in recs if "val" in x][-1]["val"]["_mix"] and h["finite"]
    assert h["compare"]["ref_step"] == 4 and h["compare"]["ref_mix"] == 9.0
    assert max(x["step"] for x in recs if "loss" in x) == 6 and not (drive / "arm3_final.pt").exists()
    slots = sorted(drive.glob("arm3_slot*.pt"))
    ck = torch.load(slots[0], map_location="cpu", weights_only=False)
    assert ck["step"] == 6 and ck["sched"]["steps"] == 10                   # the schedule is CB_STEPS's
    assert {k: ck["meta"][k] for k in ARM3} == ARM3 and "highway" not in ck["meta"]
    a = tb.load_base(str(slots[0]))
    mix = a.backbone.mix[1]
    assert type(mix).__name__ == "HighwayMixer" and not mix.gated
    named, cfg = export_base.named_tensors(a), export_base.grilly_config(ck["meta"], a)
    assert cfg["highway"] == "off" and {k: cfg[k] for k in ARM3} == ARM3
    assert named["model.layers.1.mixer.highway.weight"].shape == (4 * 16, 16)
    assert "model.layers.1.mixer_norm.weight" in named and "model.layers.1.ffn_norm.weight" in named
    before = (drive / "arm3_metrics.jsonl").read_bytes()
    again = _run(tmp_path, cache, **arm)
    assert again.returncode == 0 and "nothing to do" in again.stdout
    assert (drive / "arm3_metrics.jsonl").read_bytes() == before


def test_the_arms_verdict_follows_the_orders_lines():
    from base_compare import MIX_LINE, arm_verdict

    def rec(mix, gn, step=2000):
        return {"step": step, "mix": mix, "copy": 4.6, "gnorm_median": gn, "finite": True,
                "compare": {"mix_diff": mix - 3.1196}}
    lines, v = arm_verdict({1: rec(3.10, 0.5), 2: rec(3.05, 0.6), 3: None})
    assert "arm 2 goes on" in v and "no halted record" in lines[2]
    assert "Nick chooses" in arm_verdict({1: rec(3.06, 0.5), 2: rec(3.05, 0.6), 3: rec(3.2, 0.4)})[1]
    assert "arm 1 goes on" in arm_verdict({1: rec(3.06, 0.5), 2: rec(3.0, 1.2), 3: rec(MIX_LINE + 1e-4, 0.4)})[1]
    assert "no arm passes" in arm_verdict({1: rec(3.0, 0.5, step=1500), 2: None, 3: rec(3.0, None)})[1]


def test_each_step_record_carries_the_printed_mfu_and_eta(tmp_path):
    """The page's step line (order 0182; Nick 2026-12-31): MFU and eta, printed before, are in the record too, finite
    only (a card with no peak records no MFU, as on this CPU without CB_PEAK_TFLOPS)."""
    r = _run(tmp_path, _corpus(tmp_path), CB_NAME="mf", CB_HIGHWAY="off", CB_PEAK_TFLOPS="100", CB_CKPT_MIN="0")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    recs = [json.loads(x) for x in open(tmp_path / "drive" / "mf_metrics.jsonl", encoding="utf-8")]
    steps = [x for x in recs if "loss" in x]
    assert steps and all(0 < x["mfu"] < 1 for x in steps) and any("eta_h" in x for x in steps)
    assert all(x["eta_h"] >= 0 for x in steps if "eta_h" in x)
    total = [x for x in recs if x.get("event") == "steps_total"]     # CB_STEPS=10: the total, logged before step 1
    assert total and total[0]["steps"] == 10 and recs.index(total[0]) < recs.index(steps[0])
    assert not any(x.get("event") == "sized" for x in recs)          # "sized" stays the record of a resize by speed
    vals = [x for x in recs if isinstance(x.get("val"), dict)]       # each validation's seconds, each slot's stall
    assert vals and all(x["val_s"] >= 0 for x in vals)
    saves = [x for x in recs if x.get("event") == "ckpt"]
    assert saves and all(x["save_s"] >= 0 and isinstance(x["step"], int) for x in saves)
