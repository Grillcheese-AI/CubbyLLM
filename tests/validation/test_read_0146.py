"""Order 0146's read (``validation/read_0146.py``, ``read_0146_lines.py``): the AUROC against a brute count, the
windows hold each label after context, a cleanup tie is wrong, and the lines count each group and verdict as the order
registers them. The model-reading part runs a tiny model through the trainer, so it is in ``test_qfhrr_train_0146``'s
lock group (it imports the trainer)."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / "validation")]
import read_0146 as R  # noqa: E402
import read_0146_lines as RL  # noqa: E402
from cubbyllm.model.heads.qfhrr_codes import entity_bins  # noqa: E402


def test_the_auroc_is_the_share_of_right_wrong_pairs_ordered_ties_half():
    rng = np.random.default_rng(0)
    score, right = rng.integers(0, 5, 200).astype(float), rng.random(200) < 0.4
    brute = np.mean([1.0 if a > b else 0.5 if a == b else 0.0 for a in score[right] for b in score[~right]])
    assert abs(RL.auroc(score, right) - brute) < 1e-12
    assert RL.auroc(score, np.ones(200, bool)) is None


def test_each_label_is_read_in_the_window_that_holds_it_with_the_most_context():
    t0, seq, n = 1000, 64, 5000
    half = seq // 2
    pos = np.array([1000, 1031, 1040, 1093, 1094, 1095, 3000, 4950])
    lens = np.array([3, 3, 3, 3, 3, 3, 30, 3])
    w = R.windows_for(pos, lens, t0, n, seq)
    for p, ln, got in zip(pos, lens, w):
        starts = [s for s in range(t0, n - seq, half) if s <= p and p + ln <= s + seq] or [n - seq - 1]
        assert got == starts[0], (p, ln, got, starts[:3])         # the earliest that holds it: the most context
        assert got <= p and p + ln <= got + seq
    assert w[3] == 1032 and w[4] == 1064                          # 1093 + 3 fits [1032, 1096); 1094 + 3 doesn't


def test_cleanup_picks_the_most_agreeing_item_and_a_tie_is_wrong():
    pool = torch.from_numpy(np.stack([entity_bins(f"Q{i}") for i in range(300)]))
    q = pool[17].numpy().copy()
    q[:20] = (q[:20].astype(int) + 1) % 128
    assert R.cleanup(q, pool, torch.device("cpu"), chunk=64) == (17, 60)
    twin = torch.cat([pool, pool[17:18]])
    assert R.cleanup(pool[17].numpy(), twin, torch.device("cpu"), chunk=64)[0] == -1


def test_the_lines_count_each_group_and_say_each_verdict():
    n = 400
    rng = np.random.default_rng(1)
    pool = np.stack([entity_bins(f"Q{i}") for i in range(50)])
    item = rng.integers(0, 50, n)
    tg = {"item": item.astype(np.int32), "kind": rng.integers(0, 6, n).astype(np.uint8),
          "shared": (np.arange(n) % 10 == 0).astype(np.uint8)}
    seen = np.ones(50, np.uint8)
    seen[49] = 0
    right = rng.random(n) < 0.9
    got = {"token_right": {m: True for m in range(n)},
           "bins": {m: pool[item[m]] if right[m] else pool[(item[m] + 1) % 50] for m in range(n)},
           "conf": {m: (0.9 if right[m] else 0.2) + 0.01 * rng.random() for m in range(n)}, "conf_len": {}, "phasor": {}}
    picks = {m: (int(item[m]) if right[m] else int((item[m] + 1) % 50), 80) for m in range(n)}
    out = RL.lines(np.arange(n), tg, seen, pool, got, picks, {"qfhrr": {"arm": "C"}})
    line = (tg["shared"] == 0) & (seen[item] == 1)
    assert out["by_group"]["line/all"]["mentions"] == int(line.sum())
    assert out["concept"]["mentions"] == int(line.sum()) and out["concept"]["verdict"] == "gate met"
    assert abs(out["concept"]["top1"] - right[line].mean()) < 1e-4
    assert out["confidence"]["auroc"] == 1.0 and out["confidence"]["right"] == int(right[line].sum())
    assert out["confidence"]["verdict"] == "not read: Cowork rules"        # under 200 wrong picks: no AUROC line
    big = 2400
    item2 = rng.integers(0, 50, big)
    right2 = np.arange(big) % 2 == 0
    tg2 = {"item": item2.astype(np.int32), "kind": np.zeros(big, np.uint8), "shared": np.zeros(big, np.uint8)}
    got2 = {"token_right": {m: True for m in range(big)}, "bins": {m: pool[item2[m]] for m in range(big)},
            "conf": {m: float(right2[m]) for m in range(big)}, "conf_len": {}, "phasor": {}}
    picks2 = {m: (int(item2[m]) if right2[m] else -1, 80) for m in range(big)}
    out2 = RL.lines(np.arange(big), tg2, np.ones(50, np.uint8), pool, got2, picks2, {"qfhrr": {"arm": "C"}})
    assert out2["confidence"]["verdict"] == "gate met" and out2["concept"]["verdict"] == "between the gate and the kill"
    few = RL.lines(np.arange(50), {k: v[:50] for k, v in tg.items()}, seen, pool,
                   {k: ({m: v[m] for m in range(50)} if isinstance(v, dict) and v else v) for k, v in got.items()},
                   {m: picks[m] for m in range(50)}, {"qfhrr": {"arm": "C"}})
    assert few["concept"]["verdict"] == "not read: Cowork rules"         # under 200 mentions
    ctl = RL.lines(np.arange(n), tg, seen, pool, {**got, "bins": {}, "conf": {}}, {}, {})
    assert ctl["arm"] == "control" and "concept" not in ctl and ctl["by_group"]["line/all"]["token_right"] == 1.0
    count = np.arange(50, dtype=np.uint32) * 7                  # item 0 unseen, item 49 the most counted
    RL.TOP, keep = 5, RL.TOP
    try:
        bc = RL.lines(np.arange(n), tg, count, pool, got, picks, {"qfhrr": {"arm": "C"}}, by_count=True)["by_count"]
    finally:
        RL.TOP = keep
    on_line = (tg["shared"] == 0) & (count[item] > 0)
    top = on_line & (item >= 45)
    assert bc["top_min_count"] == 45 * 7 and bc["top_5"]["all"]["mentions"] == int(top.sum())
    assert sum(g["all"]["mentions"] for g in bc.values() if isinstance(g, dict)) == int(on_line.sum())
    assert bc["8-31"]["all"]["mentions"] == int((on_line & ~top & (count[item] >= 8) & (count[item] <= 31)).sum())
    for g in ("top_5", "32-255"):
        assert sum(bc[g][k]["mentions"] for k in bc[g] if k != "all") == bc[g]["all"]["mentions"]
        k = on_line & (top if g == "top_5" else ~top & (count[item] >= 32) & (count[item] <= 255))
        assert abs(bc[g]["all"]["top1"] - right[k].mean()) < 1e-4


def test_the_token_line_and_the_seeds_read_as_the_order_registers():
    ctl, other = {"bpc": 1.200}, {"bpc": 1.204}
    assert RL.token_line({"bpc": 1.209}, ctl, other) == {"delta": 0.009, "verdict": "gate met", "controls_spread": 0.004}
    assert RL.token_line({"bpc": 1.215}, ctl)["verdict"] == "between the gate and the kill"
    assert RL.token_line({"bpc": 1.2201}, ctl)["verdict"] == "killed"
    assert RL.by_seed("gate met", "gate met") == "met" and RL.by_seed("killed", "killed") == "killed"
    assert RL.by_seed("gate met", "killed") == RL.by_seed("not read: Cowork rules", "gate met") == "between: Cowork rules"


def test_a_read_draws_the_first_of_each_group_in_one_seeded_order():
    rng = np.random.default_rng(3)
    split = rng.integers(0, 3, 50_000).astype(np.uint8)
    shared = rng.random(50_000) < 0.3
    line = ~shared & (rng.random(50_000) < 0.6)
    unseen = ~shared & ~line
    groups, most = {"line": line, "shared": shared, "unseen": unseen}, {"line": 700, "shared": 50, "unseen": 20}
    a = R.mentions(split, "dev", groups, most)
    assert np.array_equal(a, R.mentions(split.copy(), "dev", {k: v.copy() for k, v in groups.items()}, most))
    order = np.random.default_rng(146).permutation(np.flatnonzero(split == 1))
    want = np.sort(np.concatenate([order[groups[g][order]][:most[g]] for g in groups]))
    assert np.array_equal(a, want) and (split[a] == 1).all()
    assert [int(groups[g][a].sum()) for g in groups] == [700, 50, 20]
    every = R.mentions(split, "held", groups, {g: 10**6 for g in groups})
    assert np.array_equal(every, np.flatnonzero(split == 2))


class _Loaded:
    def __init__(self, count):
        self.qfhrr_seen = count


def test_a_reads_seen_is_its_own_count_else_the_named_runs_else_the_builds(tmp_path):
    import qfhrr_train_0146 as Q
    pool_seen = np.zeros(20, np.uint8)
    pool_seen[[1, 2, 3]] = 1
    own = np.zeros(20, np.uint32)
    own[[2, 5]] = [3, 1]
    count, rec = R.seen_for(_Loaded(own), None, pool_seen, 20)
    assert np.array_equal(count, own) and rec["from"] == "own" and rec["items"] == 2 and rec["marks"] == 4
    other = np.zeros(20, np.uint32)
    other[[2, 5]] = [9, 9]                           # the same items, other counts: the same hash
    path = tmp_path / "other_final.pt"
    Q._COUNT, keep = other, Q._COUNT
    try:
        torch.save({"step": 1, **Q.extra()}, path)
    finally:
        Q._COUNT = keep
    got, rec2 = R.seen_for(_Loaded(None), str(path), pool_seen, 20)
    assert np.array_equal(got, other) and rec2["from"] == "other_final.pt" and rec2["sha"] == rec["sha"]
    build, rec3 = R.seen_for(_Loaded(None), None, pool_seen, 20)
    assert np.array_equal(build, pool_seen) and rec3["from"] == "build" and rec3["sha"] != rec["sha"]
    with pytest.raises(SystemExit):
        R.seen_for(_Loaded(own), str(path), pool_seen, 20)          # a count of its own and another's
    with pytest.raises(SystemExit):
        R.seen_for(_Loaded(None), None, pool_seen, 21)              # another pool
    torch.save({"step": 1}, tmp_path / "none.pt")
    with pytest.raises(SystemExit):
        R.seen_for(_Loaded(None), str(tmp_path / "none.pt"), pool_seen, 20)


def test_the_pool_index_gives_the_cleanups_answer_ties_included():
    rng = np.random.default_rng(5)
    pool = torch.from_numpy(rng.integers(0, 128, (3000, 80), dtype=np.uint8))
    pool[2999] = pool[1234]                                         # a twin: a query on it ties
    pool[:500, 7] = 3                                               # a crowded bin in one block
    idx = R.PoolIndex(pool, torch.device("cpu"))
    queries = [pool[i].numpy().copy() for i in (0, 1234, 2500)]
    for q, keep in zip(queries, (80, 80, 25)):
        q[keep:] = rng.integers(0, 128, 80 - keep)
    queries += [rng.integers(0, 128, 80).astype(np.uint8), np.full(80, 127, np.uint8)]
    for q in queries:
        assert idx.best(q) == R.cleanup(q, pool, torch.device("cpu"), chunk=700)
    assert idx.best(queries[1])[0] == -1 and idx.best(queries[0]) == (0, 80)
