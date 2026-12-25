"""Order 0146's count before any run (``validation/count_0146_lines.py``): its bins, its tops and its estimated run,
each against a brute-force count on a planted folder."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import count_0146_lines as C  # noqa: E402


def test_the_bins_split_every_count_once_with_zero_apart():
    c = np.array([0, 1, 2, 3, 4, 7, 8, 31, 32, 255, 256, 10**6])
    assert C.by_bin(c) == {"0": 1, "1": 1, "2-3": 2, "4-7": 2, "8-31": 2, "32-255": 2, "256+": 2}


def test_tops_are_the_share_held_by_the_most_frequent_items():
    items = np.array([5] * 50 + [6] * 30 + list(range(100, 120)))
    t = C.tops(items)
    assert t["10"] == round((50 + 30 + 8) / 100, 4) and t["100"] == 1.0 and C.tops(np.zeros(0, int))["10"] is None


def test_the_run_estimate_counts_the_train_marks_inside_its_windows():
    rng = np.random.default_rng(1)
    pos = np.sort(rng.choice(100000, 3000, replace=False)).astype(np.uint32)
    item = rng.integers(0, 40, 3000).astype(np.int32)
    marks = rng.random(3000) < 0.7
    got, windows, n = C.run_counts(pos, item, marks, 90000, 0.5, 64 * 20 * 2, 64, 3, 40)
    starts = np.random.default_rng(3).integers(0, 90000 - 64 - 1, windows)
    want = np.zeros(40, int)
    for s in starts:
        for k in np.flatnonzero((pos >= s) & (pos < s + 64) & marks):
            want[item[k]] += 1
    assert windows == 20 and np.array_equal(got, want) and n == want.sum()


def test_a_planted_folder_is_counted_by_kind_group_and_bin(tmp_path):
    rng = np.random.default_rng(0)
    m, n = 4000, 60
    f = tmp_path / "t"
    f.mkdir()
    pos = np.arange(0, m * 5, 5, dtype=np.uint32)
    item = rng.integers(0, n, m).astype(np.int32)
    kind = rng.integers(0, 6, m).astype(np.uint8)
    split = np.where(np.arange(m) > 3500, 2, 0).astype(np.uint8)
    shared = (rng.random(m) < 0.1).astype(np.uint8)
    for name, a in (("pos.u32", pos), ("item.i32", item), ("kind.u8", kind), ("split.u8", split),
                    ("shared.u8", shared)):
        a.tofile(f / f"entities.qfhrr.{name}")
    train = (split == 0) & (kind != 0)
    seen = np.zeros(n, np.uint8)
    seen[item[split == 0]] = 1
    seen.tofile(f / "pool.seen.u8")
    (f / "meta.json").write_text(json.dumps({"tokens": m * 5 + 100}))
    out = tmp_path / "o.json"
    assert C.main(["--targets", str(f), "--tail", "2600", "--out", str(out), "--tokens", "5e4", "--share", "1"]) == 0
    r = json.loads(out.read_text())
    held = np.flatnonzero(split == 2)
    tc = np.bincount(item[train], minlength=n)
    for k in range(6):
        sel = held[(kind[held] == k) & (shared[held] == 0) & (seen[item[held]] == 1)]
        assert r["by_build_seen"][f"line/{C.KINDS[k]}"]["mentions"] == len(sel)
        assert r["by_build_seen"][f"line/{C.KINDS[k]}"]["train_count"] == C.by_bin(tc[item[sel]])
    total = sum(r[b][f"{g}/{C.KINDS[k]}"]["mentions"] for b in ("by_build_seen",) for g in ("line", "shared", "unseen")
                for k in range(6))
    assert total == len(held) == r["mentions"] and "tops" in r["by_run_seen"]["line/fact_all"]
