"""Order 0146, arms B and B-D: a fact mention's target is its whole fact (Cowork, 2026-12-25 07:35).

The codes: an item's are unchanged; binding adds the role's bins, and unbinding a bundle by a role leaves that slot's
code nearest. The losses: arm B's cosine takes the bundle's angle, arm P's path is unchanged; arm B-D's cross-entropy
puts 1/3 on each bound bin. The hook: the marks are the train fact mentions with a property and a subject in the pool,
their targets the facts, and the count is kept a role across a checkpoint.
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
sys.path[:0] = [str(HERE.parents[1] / "validation")]
import qfhrr_train_0146 as Q  # noqa: E402
from cubbyllm.model.heads import qfhrr_codes as C  # noqa: E402

PROPS = [31, 106, 27, 19]                     # four of 0109's properties, in its order


def test_an_items_code_is_unchanged_and_a_bundle_unbinds_to_its_slots():
    assert C.entity_bins("Q42")[:5].tolist() == [107, 21, 103, 96, 126]     # the built pool's codes rest on it
    assert np.array_equal(C.relation_bins(106), C.seeded_bins("p:P106"))
    s, r, o = C.entity_bins("Q1"), C.relation_bins(106), C.entity_bins("Q2")
    th = C.fact_bins(s, r, o).astype(float) * 2 * math.pi / C.L
    want = np.arctan2(np.sin(th).sum(-1), np.cos(th).sum(-1)) % (2 * math.pi)
    assert np.allclose(C.fact_angle(s, r, o), want, atol=1e-5)
    others = np.stack([C.seeded_bins(f"x:{i}") for i in range(1000)])
    score = lambda a, codes: np.cos(a - codes * (2 * math.pi / C.L)).sum(-1)  # noqa: E731   the read's cleanup
    for role, code in (("s", s), ("r", r), ("o", o)):                   # each slot's code is the nearest by cosine,
        a = C.unbind(C.fact_angle(s, r, o), role)                       # not by its exact bins: a phase-only bundle
        assert score(a, code) > score(a, others).max()
    near = np.round(C.unbind(C.bind(s, "s").astype(float) * 2 * math.pi / C.L, "s") / (2 * math.pi / C.L))
    assert np.array_equal(near.astype(int) % C.L, s)


def test_arm_bs_loss_takes_the_angle_and_arm_ps_is_unchanged():
    from cubbyllm.model.heads.qfhrr_phase import PhaseLoss
    loss = PhaseLoss()
    angle = torch.rand(4, C.K) * 2 * math.pi
    phasor = torch.stack([angle.cos(), angle.sin()], -1)
    total, parts = loss(phasor, torch.zeros(4, C.K, dtype=torch.long), None, target_angle=angle)
    assert float(parts["phase"]) < 1e-6
    bins = torch.randint(0, C.L, (4, C.K))
    a, _ = loss(phasor, bins)
    b, _ = loss(phasor, bins, None, target_angle=bins.float() * (2 * math.pi / C.L))
    assert torch.allclose(a, b)


def test_arm_bds_target_is_a_third_on_each_bound_bin():
    from cubbyllm.model.heads.qfhrr_phase import BinHead
    head = BinHead(8)
    logits = torch.randn(3, C.K, C.L)
    three = torch.randint(0, C.L, (3, C.K, 3))
    soft, _ = head.loss(logits, three)
    logp = logits.log_softmax(-1)
    want = -(logp.gather(-1, three).mean(-1)).mean() / math.log(C.L)
    assert torch.allclose(soft, want)
    one = torch.randint(0, C.L, (3, C.K))
    same, _ = head.loss(logits, one[..., None].expand(-1, -1, 3))
    hard, _ = head.loss(logits, one)
    assert torch.allclose(same, hard)                                       # coinciding bins add


def _facts(folder: pathlib.Path, n_tokens: int = 5000, every: int = 7, seed: int = 0) -> pathlib.Path:
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    pos = np.arange(3, n_tokens - 1, every, dtype=np.uint32)
    m = len(pos)
    kind = rng.integers(0, 6, m).astype(np.uint8)
    prop = np.where(kind >= 4, rng.integers(0, len(PROPS), m), 255).astype(np.uint8)
    subj = rng.integers(-1, 50, m).astype(np.int32)                         # -1: no pool index
    split = np.where(pos > n_tokens - 400, 2, 0).astype(np.uint8)
    for name, a in (("pos.u32", pos), ("item.i32", rng.integers(0, 50, m).astype(np.int32)), ("kind.u8", kind),
                    ("split.u8", split), ("len.u8", np.ones(m, np.uint8)), ("prop.u8", prop), ("subj.i32", subj)):
        a.tofile(folder / f"entities.qfhrr.{name}")
    np.stack([C.entity_bins(f"Q{i}") for i in range(50)]).tofile(folder / "pool.codes.u8")
    (folder / "meta.json").write_text(json.dumps({"date": "test", "pool": 50, "kept": m, "target": "T2",
                                                  "props": PROPS}))
    return folder


@pytest.mark.parametrize("arm", ["B", "BD"])
def test_a_fact_arms_marks_are_the_train_facts_and_their_targets_the_whole_fact(tmp_path, monkeypatch, arm):
    monkeypatch.setenv("CB_QFHRR_HEAD", arm)
    monkeypatch.delenv("CB_QFHRR_KINDS", raising=False)
    t = Q.Targets(_facts(tmp_path / "t"))
    cols, bins, items, angle = t.marked(100, 400)
    pos, kind, prop, subj = (np.asarray(a) for a in (t.pos, t.kind, t.prop, t.subj))
    rows = [k for k, p in enumerate(pos) if 100 <= p < 500 and kind[k] >= 4 and subj[k] >= 0 and t.split[k] == 0]
    assert cols.tolist() == [int(pos[k]) - 100 for k in rows] and len(rows) > 5
    assert items.tolist() == [[int(subj[k]), int(t.item[k])] for k in rows]
    codes = np.asarray(t.codes)
    s, o = codes[[int(subj[k]) for k in rows]], codes[[int(t.item[k]) for k in rows]]
    r = np.stack([C.relation_bins(PROPS[int(prop[k])]) for k in rows])
    if arm == "BD":
        assert angle is None and np.array_equal(bins, C.fact_bins(s, r, o))
    else:
        assert np.allclose(angle, C.fact_angle(s, r, o))
        assert np.array_equal(bins, np.round(angle / (2 * math.pi / C.L)).astype(int) % C.L)
    x = torch.zeros(3, 400, dtype=torch.long)
    _, m = Q.mark(t, (x, x), [(0, "books", 0), (1, "entities", 100), (2, "entities", 4700)], 400)
    assert m.bins.shape == ((len(rows), C.K, 3) if arm == "BD" else (len(rows), C.K)) and m.items.shape == (len(rows), 2)
    assert (m.angle is None) == (arm == "BD") and (arm == "BD" or m.to("cpu").angle.shape == (len(rows), C.K))
    _, none = Q.mark(t, (x, x), [(0, "books", 0)], 400)                  # a batch with no entities window
    assert none.rows.numel() == 0 and (arm == "BD" or none.angle.shape == (0, C.K))
    monkeypatch.setenv("CB_QFHRR_KINDS", "alias_en,fact_en")
    with pytest.raises(SystemExit, match="fact kinds only"):
        Q.kinds()


@pytest.mark.parametrize("arm", ["B", "BD"])
def test_the_loss_reaches_the_head_and_the_count_is_kept_a_role_across_a_checkpoint(tmp_path, monkeypatch, arm):
    monkeypatch.setenv("CB_QFHRR_HEAD", arm)
    monkeypatch.delenv("CB_QFHRR_KINDS", raising=False)
    monkeypatch.setenv("CB_QFHRR_TARGETS", str(_facts(tmp_path / "t")))
    monkeypatch.setattr(Q, "_COUNT", None)                              # attach's counts are put back after
    monkeypatch.setattr(Q, "_SUBJ", None)
    model = torch.nn.Module()
    t = Q.attach(model, {"D": 12}, "cpu")
    x = torch.zeros(2, 400, dtype=torch.long)
    _, m = Q.mark(t, (x, x), [(0, "entities", 100), (1, "entities", 1100)], 400)
    loss = Q.head_loss(model, torch.randn(2, 400, 12), m)
    loss.backward()
    assert all(p.grad is not None for p in model.qfhrr.parameters())
    subj, obj = np.bincount(m.items[:, 0], minlength=50), np.bincount(m.items[:, 1], minlength=50)
    assert np.array_equal(Q._SUBJ, subj) and np.array_equal(Q._COUNT, obj)
    ck = Q.extra()
    assert set(ck) == {Q.SEEN_KEY, Q.SUBJ_KEY}
    Q.attach(torch.nn.Module(), {"D": 12}, "cpu")                          # a fresh run, then its resume
    Q.restored(ck)
    assert np.array_equal(Q.seen_of(ck, Q.SUBJ_KEY), subj) and np.array_equal(Q._SUBJ, subj)
    assert np.array_equal(Q._COUNT, obj) and Q.stats()["seen_subjects"] == int((subj > 0).sum())
