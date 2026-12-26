"""Order 0144, item 3: the small session stages only what it draws (``validation/pod/stage_sizes_0144.py``), and
``make_base_cache.py --fracs`` takes each shard's own fraction.

- a shard's staged training tokens are its share x the run's tokens x the margin, capped at the shard; a small
  shard and a shard built for 0144 are whole; each slice is drawn 1 / margin passes;
- on tiny shards: the staged shard is its evenly spaced blocks and then its original held-out tail, byte for byte;
  ``_sizes.json`` keeps the original sizes and ``_holdout.json`` the tails; a shard ``--fracs`` doesn't name takes
  ``--frac``.
``make_base_cache``'s table imports the trainer, so the last test runs under the card's lock.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "validation", "pod"))

import stage_sizes_0144 as S  # noqa: E402


def test_the_fractions():
    src = [{"name": "big", "tokens_train": 10_000_000_000, "b": {"share": 0.2}},
           {"name": "mid", "tokens_train": 1_000_000_000, "b": {"share": 0.5}},
           {"name": "small", "tokens_train": 100_000_000, "b": {"share": 0.1}},
           {"name": "new", "tokens_train": None, "b": {"share": 0.08}}]
    got = S.fracs(src, 2e9, margin=1.25, keep_small=200_000_000)
    assert got["big"][0] == pytest.approx(0.2 * 2e9 * 1.25 / 1e10) and got["big"][2] == pytest.approx(0.8)
    assert got["mid"][0] == 1.0 and got["mid"][2] == pytest.approx(1.0)     # capped: drawn once over
    assert got["small"] == (1.0, 100_000_000, pytest.approx(2.0))
    assert got["new"] == (1.0, None, None)


def test_the_run_tokens():
    assert S.run_tokens(3.0, 1.12, 0.40, 503.0) == pytest.approx(10800 * 503e12 * 0.40 / 1.12e9)


def test_make_base_cache_takes_each_shards_fraction(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    block = 1 << 20
    shards = {"a": 6 * block, "b": 5 * block}
    for i, (name, n) in enumerate(shards.items()):
        np.arange(i * 10**8, i * 10**8 + n, dtype=np.uint32).tofile(src / f"{name}.u32")
    (tmp_path / "fracs.json").write_text(json.dumps({"fracs": {"a": 0.5}}), encoding="utf-8")
    env = {**os.environ, "CB_NO_GRILLY": "1"}
    r = subprocess.run([sys.executable, os.path.join(ROOT, "validation", "make_base_cache.py"), "--src", str(src),
                        "--dst", str(dst), "--frac", "0.25", "--fracs", str(tmp_path / "fracs.json"),
                        "--keep-small", "0", "--val-tokens", "1000", "--run-tokens", "1e6"],
                       capture_output=True, text=True, env=env, cwd=ROOT, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    sizes = json.load(open(dst / "_sizes.json", encoding="utf-8"))
    hold = json.load(open(dst / "_holdout.json", encoding="utf-8"))
    sub = json.load(open(dst / "_subset.json", encoding="utf-8"))
    assert sub["fracs"] == "fracs.json"
    for i, (name, n) in enumerate(shards.items()):
        h = min(1000, int(0.05 * n))
        assert hold[name] == h and sizes[name] == n - h                     # the original sizes: the same mix
        train = n - h
        k = int(np.ceil((0.5 if name == "a" else 0.25) * train / block))
        starts = sub["shards"][name]["starts"]
        assert len(starts) == k == {"a": 3, "b": 2}[name]
        full = np.fromfile(src / f"{name}.u32", dtype=np.uint32)
        got = np.fromfile(dst / f"{name}.u32", dtype=np.uint32)
        want = np.concatenate([full[s:s + block] for s in starts] + [full[train:]])
        assert np.array_equal(got, want)                                    # blocks, then the tail, byte for byte
        assert starts[0] == 0 and starts[-1] == train - block               # spread over the whole shard
