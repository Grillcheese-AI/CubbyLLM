"""Order 0107: train_colab's held-out read (``CB_HELD``). The tails are cut from what training draws and are exactly
the ones train_base holds out; the step counts follow the order's definitions."""
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "validation"))

import train_held  # noqa: E402
from cubbyllm.training import WeightedCorpusPipeline  # noqa: E402


def _cache(tmp_path):
    np.arange(0, 10_000, dtype=np.uint32).tofile(tmp_path / "a.u32")
    np.arange(50_000, 54_000, dtype=np.uint32).tofile(tmp_path / "b.u32")
    (tmp_path / "_holdout.json").write_text(json.dumps({"a": 1_500}), encoding="utf-8")
    return str(tmp_path)


def test_the_tails_are_train_bases_and_training_never_draws_them(tmp_path):
    d = _cache(tmp_path)
    pipe = WeightedCorpusPipeline([{"name": "a"}, {"name": "b"}], "tok.json", d, seed=0, cache_only=True).prepare()
    lengths = train_held.tail_lengths(d, pipe.source_token_counts())
    assert lengths == {"a": 1_500, "b": 200}                         # _holdout.json's, else min(val, 5%)
    tails = pipe.hold_out(lengths)
    assert int(tails["a"][0]) == 8_500 and len(tails["a"]) == 1_500 and int(tails["b"][0]) == 53_800
    seen = set()
    batches = pipe.batches(4, 16)
    for _ in range(300):
        x, y = next(batches)
        seen |= set(x.flatten().tolist()) | set(y.flatten().tolist())
    assert max(t for t in seen if t < 50_000) < 8_500 and max(seen) < 53_800


def test_hold_out_is_never_called_by_default(tmp_path):
    d = _cache(tmp_path)
    pipe = WeightedCorpusPipeline([{"name": "a"}], "tok.json", d, seed=0, cache_only=True).prepare()
    assert pipe.source_token_counts()["a"] == 10_000


def test_the_windows_are_fixed_and_inside_the_tail():
    w = train_held.windows_of(np.arange(100), 9, 4)
    assert w.shape == (4, 10) and w[0, 0] == 0 and w[-1, -1] == 99
    assert len(train_held.windows_of(np.arange(5), 9, 4)) == 0


def test_the_spike_and_divergence_counts():
    flat = [2.0] * 200
    assert train_held.spikes(flat) == {"spikes": 0, "longest_over_2x": 0, "nan": False, "diverged": False}
    one = flat[:100] + [3.5] + flat[100:]
    assert train_held.spikes(one)["spikes"] == 1
    long = flat[:100] + [5.0] * 60
    r = train_held.spikes(long)
    assert r["longest_over_2x"] > 50 and r["diverged"]
    assert train_held.spikes(flat[:50] + [math.nan])["diverged"]


def test_the_step_log_appends(tmp_path):
    p = str(tmp_path / "ck.pt.steps.tsv")
    train_held.StepLog(p).write(1, 2.5, 0.75)
    train_held.StepLog(p).write(2, 2.4, None)
    assert open(p, encoding="utf-8").read() == "1\t2.500000\t0.7500\n2\t2.400000\t\n"


def test_the_notebook_has_hd4s_settings_and_parses():
    import subprocess
    subprocess.run([sys.executable, os.path.join(ROOT, "notebooks", "_build_highway_0107.py")], check=True,
                   capture_output=True)
    nb = json.load(open(os.path.join(ROOT, "notebooks", "highway_0107.ipynb"), encoding="utf-8"))
    src = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    for k, v in {"CB_D": "512", "CB_L": "8", "CB_WINDOW": "512", "CB_B": "32", "CB_S": "1024", "CB_STEPS": "30000",
                 "CB_LR": "3e-4", "CB_WARMUP": "2000", "CB_ATTN_EVERY": "3", "CB_HELD": "1"}.items():
        assert f'"{k}": "{v}"' in src, k
    assert "token_cache_base" in src and '["off", "mixer", "both"]' in src
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            lines = [(l[:len(l) - len(l.lstrip())] + "pass") if l.lstrip().startswith("!") else l
                     for l in "".join(c["source"]).split("\n")]
            compile("\n".join(lines), "cell", "exec")
