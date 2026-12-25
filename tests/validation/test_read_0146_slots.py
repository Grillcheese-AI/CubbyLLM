"""Order 0146, the slots read of arms B and B-D (``validation/read_0146_slots.py``).

The cleanup scores every candidate as the sum of a table at its bins, a tie wrong; from the exact target each slot
cleans up to its own item; the threshold is dev's 99th percentile of the wrong picks' margins (none with no wrong
pick); the line reads a slot kind only from 200 handed, meets under 2% on every kind read and is killed over 5% on
any. With the trainer (a subprocess, under the card lock as the suite is): a run of each arm reads end to end.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "validation"), str(HERE)]
import read_0146_slots as S  # noqa: E402
from cubbyllm.model.heads import qfhrr_codes as C  # noqa: E402

CPU = torch.device("cpu")


def test_the_cleanup_is_the_top_sum_of_the_table_at_the_bins_and_a_tie_is_wrong():
    rng = np.random.default_rng(0)
    tab = torch.from_numpy(rng.random((5, C.K, C.L)).astype(np.float32))
    codes = rng.integers(0, C.L, (300, C.K)).astype(np.uint8)
    pick, margin = S.best(tab, torch.from_numpy(codes), CPU, chunk=70, q=2)
    score = np.take_along_axis(tab.numpy()[:, None], codes[None, ..., None].astype(np.int64), -1)[..., 0].sum(-1)
    top = np.sort(score, 1)[:, ::-1]
    assert pick.tolist() == score.argmax(1).tolist()
    assert np.allclose(margin, (top[:, 0] - top[:, 1]) / C.K, atol=1e-5)
    twin = np.concatenate([codes, codes[:1]])                          # two candidates with the same code
    tied, _ = S.best(tab, torch.from_numpy(twin), CPU)
    assert all(t == -1 for t, p in zip(tied, pick) if p == 0)


@pytest.mark.parametrize("arm", ["B", "BD"])
def test_from_the_exact_target_each_slot_cleans_up_to_its_own_item(arm):
    pool = np.stack([C.entity_bins(f"Q{i}") for i in range(2000)])
    rel = np.stack([C.relation_bins(p) for p in range(1, 36)])
    s, r, o = [3, 17, 900], [0, 5, 34], [4, 1999, 3]
    if arm == "B":
        got = C.fact_angle(pool[s], rel[r], pool[o])
    else:
        b = C.fact_bins(pool[s], rel[r], pool[o]).astype(np.int64)
        got = np.zeros((3, C.K, C.L), np.float32)
        for j in range(3):
            np.add.at(got, (np.arange(3)[:, None], np.arange(C.K)[None, :], b[..., j]), 1 / 3)
    for role, cands, want in (("s", pool, s), ("r", rel, r), ("o", pool, o)):
        pick, margin = S.best(S.tables(got, role, arm), torch.from_numpy(cands), CPU)
        assert pick.tolist() == want and (margin > 0).all()


def test_the_threshold_is_devs_99th_percentile_of_the_wrong_picks_and_none_hands_all():
    margin = np.arange(200, dtype=np.float32) / 200
    wrong = np.zeros(200, bool)
    assert S.threshold(margin, wrong) is None
    wrong[:100] = True
    assert abs(S.threshold(margin, wrong) - np.percentile(margin[:100], 99)) < 1e-9


def test_the_line_reads_a_kind_from_200_handed_meets_under_2_percent_and_is_killed_over_5():
    def held(**shares):
        return {k: {"handed": h, "wrong_share": w} for k, (h, w) in shares.items()}
    ok = S.line(held(subject=(199, 0.5), relation=(5000, 0.001), object=(300, 0.019)))
    assert ok["kinds_read"] == ["object", "relation"] and ok["meets"] and not ok["killed"]  # the subject unread
    mid = S.line(held(subject=(400, 0.03), relation=(5000, 0.0), object=(300, 0.01)))
    assert not mid["meets"] and not mid["killed"]
    bad = S.line(held(subject=(400, 0.051), relation=(5000, 0.0), object=(300, 0.0)))
    assert bad["killed"] and not bad["meets"]
    none = S.line(held(subject=(10, 0.0)))
    assert none["kinds_read"] == [] and not none["meets"] and not none["killed"]


def test_by_count_puts_each_slot_in_its_items_bin_with_the_never_trained_apart():
    count = np.array([0, 1, 3, 300], np.uint32)
    truth = np.array([0, 0, 1, 2, 3, 3])
    handed = np.array([False, True, True, True, True, False])
    rec = S.by_count(count, truth, handed, np.array([False, True, False, False, False, False]))
    assert rec["0"] == {"slots": 2, "handed": 1, "wrong_handed": 1, "refused_share": 0.5}
    assert rec["1"]["slots"] == 1 and rec["2-3"]["slots"] == 1 and rec["256+"] == {
        "slots": 2, "handed": 1, "wrong_handed": 0, "refused_share": 0.5}


def _split(folder: pathlib.Path, n_tokens: int) -> pathlib.Path:
    """The fact fixture's tail in two: dev before the last 400 tokens, held-out in them."""
    pos = np.fromfile(folder / "entities.qfhrr.pos.u32", np.uint32)
    np.select([pos > n_tokens - 400, pos > n_tokens - 800], [2, 1], 0).astype(np.uint8).tofile(
        folder / "entities.qfhrr.split.u8")
    return folder


@pytest.mark.parametrize("arm", ["B", "BD"])
def test_a_run_of_each_arm_trains_on_its_facts_and_reads_end_to_end(tmp_path, arm):
    import test_qfhrr_facts_0146 as TF
    import test_qfhrr_train_0146 as TQ
    cache = TQ._cache(tmp_path)
    tg = _split(TF._facts(tmp_path / "t", 20000, every=3), 20000)
    run = TQ._run(tmp_path / "r", cache, CB_NAME="r", CB_QFHRR_HEAD=arm, CB_QFHRR_TARGETS=str(tg))
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]
    ck = next((tmp_path / "r" / "drive").rglob("r_final.pt"))
    saved = torch.load(ck, map_location="cpu", weights_only=False)
    import qfhrr_train_0146 as Q
    assert saved["meta"]["qfhrr"]["arm"] == arm and Q.SUBJ_KEY in saved
    assert Q.seen_of(saved).sum() == Q.seen_of(saved, Q.SUBJ_KEY).sum() > 0     # one subject and one object a mark
    out = tmp_path / "slots.json"
    assert S.main(["--ckpt", str(ck), "--targets", str(tg), "--shard", str(cache / "entities.u32"),
                   "--tail", "800", "--seq", "32", "--batch", "4", "--max", "1000", "--out", str(out)]) == 0
    rec = json.loads(out.read_text(encoding="utf-8"))
    rows = S.fact_rows(S.facts(tg))
    split = np.fromfile(tg / "entities.qfhrr.split.u8", np.uint8)
    assert rec["mentions"] == {"dev": int((split[rows] == 1).sum()), "held": int((split[rows] == 2).sum())}
    assert set(rec["dev"]) == set(rec["held"]) == {"subject", "relation", "object"} and rec["relations"] == 4
    assert all(rec["held"][k]["slots"] == rec["mentions"]["held"] for k in rec["held"])
    assert "by_count" in rec["held"]["subject"] and "by_count" not in rec["held"]["relation"]
    assert rec["line"]["floor"] == 200 and math.isfinite(rec["seconds"])
