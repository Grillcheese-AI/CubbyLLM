"""Order 0146's hook in the trainer (``validation/qfhrr_train_0146.py``, behind ``CB_QFHRR_HEAD``).

The hook alone: a window's marks are the mentions predicted from its inputs, of the kinds and split asked; the
head's loss reaches the head; arm F's step always has a graph; the trunk of a checkpoint without the head loads.
With the trainer (a subprocess, ten steps of a tiny model, so it runs under the card lock as the suite does):
- marking a batch changes none of its tokens;
- a joint run logs its marks and saves the head last;
- arm F from that run's control leaves every trunk tensor as the control left it;
- the read loads the joint run's head with its trunk and reads every held-out mention.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "validation"), str(HERE)]
import qfhrr_train_0146 as Q  # noqa: E402
from cubbyllm.model.heads.qfhrr_codes import K, entity_bins  # noqa: E402


def _targets(folder: pathlib.Path, n_tokens: int, every: int = 7, seed: int = 0) -> pathlib.Path:
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    pos = np.arange(3, n_tokens - 1, every, dtype=np.uint32)
    m = len(pos)
    item = rng.integers(0, 50, m).astype(np.int32)
    kind = rng.integers(0, 6, m).astype(np.uint8)
    split = np.where(pos > n_tokens - 400, 2, 0).astype(np.uint8)
    for name, a in (("pos.u32", pos), ("item.i32", item), ("kind.u8", kind), ("split.u8", split),
                    ("len.u8", np.ones(m, np.uint8))):
        a.tofile(folder / f"entities.qfhrr.{name}")
    np.stack([entity_bins(f"Q{i}") for i in range(50)]).tofile(folder / "pool.codes.u8")
    (folder / "meta.json").write_text(json.dumps({"date": "test", "pool": 50, "kept": m, "target": "T2"}))
    return folder


def test_a_windows_marks_are_its_mentions_of_the_kinds_and_split_asked(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_QFHRR_KINDS", raising=False)
    t = Q.Targets(_targets(tmp_path / "t", 5000))
    cols, bins = t.marks(100, 64)
    pos, kind = np.asarray(t.pos), np.asarray(t.kind)
    want = [(p - 100, int(t.item[k])) for k, p in enumerate(pos) if 100 <= p < 164 and kind[k] != 0 and t.split[k] == 0]
    assert cols.tolist() == [c for c, _ in want] and len(want) > 3
    assert np.array_equal(bins, np.stack([entity_bins(f"Q{i}") for _, i in want]))
    assert len(t.marks(4700, 64)[0]) == 0                                # the held split is never a mark
    monkeypatch.setenv("CB_QFHRR_KINDS", "fact_en")
    t2 = Q.Targets(tmp_path / "t")
    assert all(t2.kind[np.searchsorted(t2.pos, 100 + c)] == 4 for c in t2.marks(100, 64)[0])
    monkeypatch.setenv("CB_QFHRR_KINDS", "fact_xx")
    with pytest.raises(SystemExit):
        Q.kinds()


def test_mark_keeps_the_batch_and_adds_the_rows_of_the_entities_windows(tmp_path):
    t = Q.Targets(_targets(tmp_path / "t", 5000))
    x, y = torch.arange(6 * 64).reshape(6, 64), torch.arange(6 * 64).reshape(6, 64) + 1
    x2, m = Q.mark(t, (x, y), [(0, "books", 100), (1, "entities", 100), (2, "entities", 900)], 64)
    assert x2 is x and m.y is y and set(m.rows.tolist()) == {1, 2}
    assert m.bins.shape == (len(m.rows), K)
    items = np.concatenate([t.marked(100, 64)[2], t.marked(900, 64)[2]])      # the marks' items, row by row
    assert np.array_equal(m.items, items) and np.array_equal(np.asarray(t.codes)[items], m.bins.numpy())
    assert m.to("cpu").items is m.items
    _, empty = Q.mark(t, (x, y), [(0, "books", 100)], 64)
    assert empty.rows.numel() == 0 and empty.bins.shape == (0, K)


class _Model:
    def __init__(self, arm, d=12):
        from cubbyllm.model.heads.qfhrr_phase import BinHead, PhaseHead, PhaseLoss
        self.qfhrr = BinHead(d) if arm == "C" else PhaseHead(d)
        self.qfhrr_loss = None if arm == "C" else PhaseLoss()
        self.qfhrr_lambda = 0.3


@pytest.mark.parametrize("arm", ["P", "C"])
def test_the_heads_loss_reaches_the_head_and_is_added_at_lambda(arm, monkeypatch):
    monkeypatch.delenv("CB_QFHRR_FREEZE", raising=False)
    torch.manual_seed(0)
    model, h = _Model(arm), torch.randn(2, 10, 12, requires_grad=True)
    marks = Q.Marked(torch.zeros(2, 10), torch.tensor([0, 1, 1]), torch.tensor([2, 0, 9]),
                     torch.randint(0, 128, (3, K)))
    ce = torch.tensor(5.0, requires_grad=True)
    total = Q.combine(model, ce, h, marks)
    q = Q.head_loss(model, h, marks)
    assert abs(float(total) - (5.0 + 0.3 * float(q))) < 1e-5
    total.backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.qfhrr.parameters())
    assert h.grad[0, 2].abs().sum() > 0 and h.grad[0, 3].abs().sum() == 0  # only the marked states
    s = Q.stats()
    assert s["marks"] == 6 and "block_agreement" in s and Q.stats() == {"marks": 0}


def test_arm_f_takes_the_heads_loss_alone_and_a_step_without_marks_still_has_a_graph(monkeypatch):
    monkeypatch.setenv("CB_QFHRR_FREEZE", "1")
    model, h = _Model("C"), torch.randn(2, 10, 12)
    none = Q.Marked(torch.zeros(2, 10), torch.zeros(0, dtype=torch.long), torch.zeros(0, dtype=torch.long),
                    torch.zeros(0, K, dtype=torch.long))
    z = Q.combine(model, torch.tensor(5.0), h, none)
    assert float(z) == 0.0 and z.requires_grad
    z.backward()


def test_the_runs_count_takes_each_trained_marks_items_and_a_resume_takes_it_back(monkeypatch):
    monkeypatch.setattr(Q, "_COUNT", np.zeros(50, dtype=np.uint32))
    model, h = _Model("C"), torch.randn(2, 10, 12)
    marks = Q.Marked(torch.zeros(2, 10), torch.tensor([0, 1, 1]), torch.tensor([2, 0, 9]),
                     torch.randint(0, 128, (3, K)), np.array([3, 7, 7]))
    Q.head_loss(model, h, marks)
    Q.head_loss(model, h, marks)
    assert Q._COUNT[3] == 2 and Q._COUNT[7] == 4 and Q._COUNT.sum() == 6     # a repeat in a batch counts twice
    ck = Q.extra()
    assert list(ck[Q.SEEN_KEY]["items"]) == [3, 7] and np.array_equal(Q.seen_of(ck), Q._COUNT)
    assert Q.stats()["seen_items"] == 2
    monkeypatch.setattr(Q, "_COUNT", np.zeros(50, dtype=np.uint32))
    Q.restored(ck)
    assert Q._COUNT[7] == 4 and Q.seen_of({}) is None
    Q.restored({})                                                           # a checkpoint without one: unchanged
    assert Q._COUNT.sum() == 6
    monkeypatch.setattr(Q, "_COUNT", np.zeros(51, dtype=np.uint32))
    with pytest.raises(SystemExit):
        Q.restored(ck)
    monkeypatch.setattr(Q, "_COUNT", None)
    assert Q.extra() == {} and "seen_items" not in Q.stats()


# ── with the trainer ─────────────────────────────────────────────────────────────────────────────────────────────
def _cache(tmp: pathlib.Path) -> pathlib.Path:
    rng = np.random.default_rng(0)
    d = tmp / "cache"
    d.mkdir()
    for n in ("books", "entities"):
        rng.integers(1, 40, 20000, dtype=np.uint32).tofile(d / f"{n}.u32")
    return d


def test_marking_a_batch_changes_none_of_its_tokens(tmp_path):
    import test_base_hw_0108 as H
    tb = H._tb()
    cache = _cache(tmp_path)
    plain = tb.Corpus(str(cache), 16, 200, 0)
    marked = tb.Corpus(str(cache), 16, 200, 0)
    marked.qfhrr = Q.Targets(_targets(tmp_path / "t", 20000))
    for step in (1, 2, 3):
        (x0, y0), (x1, m) = plain.batch(step, 0, 4, "stable"), marked.batch(step, 0, 4, "stable")
        assert torch.equal(x0, x1) and torch.equal(y0, m.y)


def _run(tmp, cache, **extra):
    import test_base_hw_0108 as H
    return H._run(tmp, cache, CB_FUSED_CE="1", CB_HIGHWAY="off", CB_CONV="0", CB_OUT_GATE="off", **extra)


def test_a_joint_run_logs_its_marks_and_arm_f_leaves_the_trunk_as_the_control_left_it(tmp_path):
    cache = _cache(tmp_path)
    tg = _targets(tmp_path / "t", 20000, every=3)
    ctl = _run(tmp_path / "ctl", cache, CB_NAME="ctl")
    assert ctl.returncode == 0, ctl.stdout[-2000:] + ctl.stderr[-2000:]
    head = {"CB_NAME": "joint", "CB_QFHRR_HEAD": "C", "CB_QFHRR_TARGETS": str(tg)}
    leg = _run(tmp_path / "joint", cache, **head, CB_STEPS="6")              # 6 steps, then resumed to 10
    assert leg.returncode == 0, leg.stdout[-2000:] + leg.stderr[-2000:]
    joint = _run(tmp_path / "joint", cache, **head)
    assert joint.returncode == 0 and "resumed" in joint.stdout, joint.stdout[-2000:] + joint.stderr[-2000:]
    _the_count_is_the_trained_marks_across_the_resume(tmp_path, cache, tg)
    lines = [json.loads(x) for x in open(tmp_path / "joint" / "drive" / "joint_metrics.jsonl") if '"qfhrr"' in x]
    assert lines and sum(r["qfhrr"]["marks"] for r in lines) > 0
    assert all(np.isfinite(r["loss"]) for r in lines)
    ck = sorted((tmp_path / "ctl" / "drive").rglob("*.pt"))
    assert ck, "the control saved no checkpoint"
    f = _run(tmp_path / "f", cache, CB_NAME="f", CB_QFHRR_HEAD="C", CB_QFHRR_TARGETS=str(tg), CB_QFHRR_FREEZE="1",
             CB_INIT_FROM=str(ck[-1]))
    assert f.returncode == 0, f.stdout[-2000:] + f.stderr[-2000:]
    a = torch.load(ck[-1], map_location="cpu", weights_only=False)
    b = torch.load(sorted((tmp_path / "f" / "drive").rglob("*.pt"))[-1], map_location="cpu", weights_only=False)
    assert len(b["params"]) > len(a["params"]) and b["meta"]["qfhrr"]["freeze"] is True
    assert all(torch.equal(p, s) for p, s in zip(a["params"], b["params"]))        # the trunk, tensor for tensor
    assert os.path.exists(tmp_path / "f" / "drive")
    _read_reads_the_joint_run(tmp_path, cache, tg)


def _the_count_is_the_trained_marks_across_the_resume(tmp_path, cache, tg):
    """The final checkpoint's count is the items of every micro-batch the two legs trained, replayed from the
    sampler: none the prefetch built past the last step, and the first leg's carried through the resume."""
    import test_base_hw_0108 as H
    tb = H._tb()
    ck = torch.load(next((tmp_path / "joint" / "drive").rglob("joint_final.pt")), map_location="cpu",
                    weights_only=False)
    corpus = tb.Corpus(str(cache), 16, 200, 0)
    corpus.qfhrr = Q.Targets(tg)
    want = np.zeros(50, dtype=np.int64)
    for step in range(1, ck["step"] + 1):                     # micro 2 x accum 2 x 16 tokens = 64 a step
        for m in range(2):
            _, mk = corpus.batch(step, m, 2, "decay" if step > ck["sched"]["decay_start"] else "stable")
            np.add.at(want, mk.items, 1)
    got = Q.seen_of(ck)
    assert ck["step"] == 10 and want.sum() > 0 and np.array_equal(got, want), (got, want)


def _read_reads_the_joint_run(tmp_path, cache, tg):
    """The read (``validation/read_0146.py``) loads the joint run's head with its trunk, tensor for tensor, and reads
    every held-out mention it is given."""
    import read_0146 as R
    import read_0146_lines as RL
    ck = sorted((tmp_path / "joint" / "drive").rglob("*.pt"))[-1]
    model, meta = R.load(str(ck), torch.device("cpu"))
    saved = torch.load(ck, map_location="cpu", weights_only=False)["params"]
    assert all(torch.equal(p.detach(), s) for p, s in zip(model.parameters(), saved)) and meta["qfhrr"]["arm"] == "C"
    split = np.fromfile(tg / "entities.qfhrr.split.u8", np.uint8)
    np.zeros(len(split), np.uint8).tofile(tg / "entities.qfhrr.shared.u8")
    np.ones(50, np.uint8).tofile(tg / "pool.seen.u8")
    arrays = R.targets(tg)                                          # the read's own loader, on item 3's names
    shard = np.fromfile(cache / "entities.u32", np.uint32)
    sel = np.flatnonzero(split == 2)
    got = R.read(model, meta, arrays, shard, len(shard) - 400, sel, 32, 4, torch.device("cpu"))
    assert set(got["token_right"]) == set(got["bins"]) == set(range(len(sel)))
    pool = np.fromfile(tg / "pool.codes.u8", np.uint8).reshape(-1, K)
    picks = {m: R.cleanup(b, torch.from_numpy(pool), torch.device("cpu")) for m, b in got["bins"].items()}
    out = RL.lines(sel, arrays, np.ones(50, np.uint8), pool, got, picks, meta)
    assert out["by_group"]["line/all"]["mentions"] == len(sel) and out["arm"] == "C"
    import read_0146_bpc as B
    ctl, _ = R.load(str(sorted((tmp_path / "ctl" / "drive").rglob("*.pt"))[-1]), torch.device("cpu"))
    own, rec = R.seen_for(model, None, np.ones(50, np.uint8), 50)
    lent, rec2 = R.seen_for(ctl, str(ck), np.ones(50, np.uint8), 50)          # the control by the joint run's
    assert rec["from"] == "own" and rec2["from"] == ck.name and np.array_equal(own, lent) and own.sum() > 0
    a, b = (B.heldout_bpc(m, meta, str(cache), 32, 2, torch.device("cpu")) for m in (ctl, model))
    assert a["tokens"] == b["tokens"] == 2 * 32 * 2 and np.isfinite(a["bpc"]) and np.isfinite(b["bpc"])
    assert model.qfhrr is not None                                  # set aside for the loss, then put back
