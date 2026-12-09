"""Order 0109 (Cowork, 2026-12-09): the probes load a train_base checkpoint (build_model + router), and a decode
state branched twice gives the same scores twice (``_clone`` used to share ``ctx_n``, which ``step`` bumps in place)."""
import pathlib
import sys

import torch

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import train_base as tb  # noqa: E402
from exp_needle_recall import _clone, prefix_state, score_from  # noqa: E402
from probe_model import load_model  # noqa: E402

META = {"kind": "cubby_base", "D": 16, "L": 4, "heads": 2, "window": 4, "attn_every": 3, "ctx": 6, "slots": 3,
        "gen_basis": 3, "gen_rank": 2, "vocab": 128, "vocab_real": 40, "mem_every": 0, "tied": False,
        "causal_ctx": True}
CPU = torch.device("cpu")


def _trained(tmp_path):
    m = tb.build_model(META, CPU, 0)
    torch.manual_seed(7)
    with torch.no_grad():                                   # weights and router unlike a fresh build's
        for p in list(tb.params_of(m)) + list(m.context_source.parameters()):
            p.add_(torch.randn_like(p) * 0.1)
    path = tmp_path / "tiny.pt"
    torch.save(tb.payload(m, None, 3, META, {}, {}), path)
    return m, torch.load(path, map_location="cpu", weights_only=False)


def test_a_base_checkpoint_loads_with_its_router(tmp_path):
    m, ck = _trained(tmp_path)
    got = load_model(ck, CPU)
    assert all(torch.equal(p, q) for p, q in zip(tb.params_of(got), tb.params_of(m)))
    assert all(torch.equal(p, q) for p, q in zip(got.context_source.parameters(), m.context_source.parameters()))
    ids = torch.tensor([3, 9, 27, 5])
    with torch.no_grad():
        assert torch.equal(prefix_state(got, ids, CPU, False)[0], prefix_state(m, ids, CPU, False)[0])


def test_branching_twice_scores_the_same(tmp_path):
    _, ck = _trained(tmp_path)
    model = load_model(ck, CPU)
    lg, st = prefix_state(model, torch.tensor([3, 9, 27]), CPU, False)
    n = float(st["ctx_n"])
    cont = torch.tensor([11, 4, 30])
    a, b = score_from(model, lg, st, cont, False), score_from(model, lg, st, cont, False)
    assert a == b and float(st["ctx_n"]) == n               # the snapshot is untouched by its branches
    assert _clone(st).keys() == st.keys()
