"""A trained checkpoint into grilly2 (order 0144): the file ``train_base.py`` writes, through ``export_base.py
--ckpt``, loaded the way the seat loads it (``cubbyllm.ops.grilly_seats.load_export``), gives the torch model's
logits over a prompt and one token at a time.

- The first session's two arms, base-v2 tied and separate, and a checkpoint with order 0146's qFHRR head, whose
  tensors the export leaves out and names in ``config.json``'s ``source``.
- The checkpoint is ``train_base.payload``'s, the trainer's own: with an optimizer's state (a resume checkpoint) and
  without it (the final).
Imports the trainer and runs grilly2 (``PYTHONPATH=<grilly2>/python``, the base-v2 port): under the card's lock.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pytest
import torch

pytest.importorskip("grilly.infer.models")        # grilly2 on the path, not grilly v1 alone
pytest.importorskip("safetensors")
import grilly  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "validation"))

import export_base  # noqa: E402
import train_base  # noqa: E402
from cubbyllm.model.build import build_model  # noqa: E402
from cubbyllm.ops.grilly_seats import load_export  # noqa: E402
from test_export_grilly_v2 import V2  # noqa: E402

META = dict(V2, D=16, L=7, heads=4, kv_heads=2, window=4, anchor_window=8, vocab=40)
S, STEP = 20, 7
CASES = {"tied": (True, False, True), "separate": (False, False, False), "qfhrr": (True, True, False)}


def _trained(tied: bool, head: bool):
    meta = dict(META, vocab_real=META["vocab"], tie_embed=tied)
    m = build_model(meta, "cpu")
    if head:                                          # as qfhrr_train_0146.attach does: the head, then the meta
        from cubbyllm.model.heads.qfhrr_phase import PhaseHead
        m.qfhrr = PhaseHead(meta["D"])
        meta["qfhrr"] = {"arm": "P", "lambda": 0.3}
    with torch.no_grad():
        for p in list(m.parameters()) + list(m.context_source.parameters()):
            p.copy_(torch.randn_like(p) * 0.3)
    return m, meta


def _checkpoint(tmp_path, m, meta, resume: bool) -> str:
    opt = torch.optim.AdamW(list(m.parameters()), lr=1e-3) if resume else None
    ck = train_base.payload(m, opt, STEP, meta, {"steps": STEP}, {"tokens_seen": STEP * 2048})
    if not resume:
        ck.pop("opt")                                 # the final's form (train_base.train, "final")
    path = str(tmp_path / f"base_{'latest' if resume else 'final'}.pt")
    torch.save(ck, path)
    return path


def _export(monkeypatch, path: str, out) -> dict:
    monkeypatch.setattr(sys, "argv", ["export_base.py", "--ckpt", path, "--out", str(out)])
    export_base.main()
    with open(out / "config.json", encoding="utf-8") as f:
        return json.load(f)


def _close(a, b, what):
    tol, worst = 1e-4 * max(1.0, float(np.abs(a).max())), float(np.abs(a - b).max())
    print(f"{what}: largest |dlogit| {worst:.2e}, bound {tol:.2e}")
    assert worst <= tol, f"{what}: {worst:.2e} > {tol:.2e}"


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_trained_checkpoint_serves_the_torch_models_logits(tmp_path, monkeypatch, case):
    tied, head, resume = CASES[case]
    tm, meta = _trained(tied, head)
    cfg = _export(monkeypatch, _checkpoint(tmp_path, tm, meta, resume), tmp_path / "export")
    src = cfg["source"]
    assert (src["step"], src["tokens"], src["checkpoint"]) == (STEP, STEP * 2048, f"base_{'latest' if resume else 'final'}.pt")
    if head:
        assert src["left_out"]["qfhrr_head"]["tensors"] == len(list(tm.qfhrr.parameters()))
    else:
        assert "left_out" not in src
    gm, _ = load_export(str(tmp_path / "export"))     # refuses a missing or an unexpected tensor
    x = torch.randint(0, meta["vocab"], (1, S), generator=torch.Generator().manual_seed(5))
    with torch.no_grad():
        want = tm.forward(x).numpy()
    ids = x.numpy().astype(np.int64)
    with grilly.no_grad():
        got = gm(grilly.from_numpy(ids)).logits.numpy()
        cache = gm.make_cache(1, 0)
        steps = np.stack([gm(grilly.from_numpy(ids[:, s:s + 1]), past_key_values=cache).logits.numpy()[0, -1]
                          for s in range(S)])
    _close(want, got, f"{case} prompt")
    _close(want[0], steps, f"{case} decode against the forward")


def test_a_head_checkpoint_whose_trunk_does_not_match_is_refused(tmp_path):
    tm, meta = _trained(True, True)
    ck = train_base.payload(tm, None, STEP, meta, {"steps": STEP}, {})
    ck["params"] = ck["params"][:len(train_base.params_of(build_model(dict(meta), "cpu")))]   # the head's dropped
    path = str(tmp_path / "cut.pt")
    torch.save(ck, path)
    with pytest.raises(SystemExit, match="no head follows"):
        export_base.load_trunk(path)
