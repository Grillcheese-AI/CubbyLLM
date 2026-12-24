"""Order 0144, guard 2a: ``CB_NO_GRILLY=1`` keeps grilly, and so the card, out of a CPU job.

Importing grilly loads its Vulkan core, which takes the card. Pinned, in a fresh interpreter with an import blocker
that records any attempt: with the flag, building a model, a forward and a backward never import grilly, and the
VSA facade reports its numpy path; the model build never calls the VSA's algebra, so the flag cannot change a weight.
Unset, the facade tries the tiers as before (``tests/ops/test_vsa.py``).
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

pytest.importorskip("torch")
ROOT = pathlib.Path(__file__).resolve().parents[2]

CHILD = r"""
import importlib.abc, json, sys
tried = []
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "grilly" or name.startswith("grilly."):
            tried.append(name)
            raise ImportError(name)
sys.meta_path.insert(0, Block())
import torch
from cubbyllm.ops import BlockCodeVSA
from cubbyllm.ops import vsa as V
for attr in ("bind", "unbind", "bundle", "codebook"):           # the build must not use the VSA's algebra
    setattr(BlockCodeVSA, attr, lambda *a, **k: (_ for _ in ()).throw(AssertionError("VSA algebra called")))
from cubbyllm.model.build import build_model
meta = {"D": 32, "L": 3, "vocab": 256, "vocab_real": 256, "ctx": 16, "slots": 4, "attn_every": 3, "window": 8,
        "heads": 4, "gen_basis": 4, "gen_rank": 4, "tie_embed": True}
m = build_model(meta, torch.device("cpu"), seed=0)
x = torch.randint(0, 256, (1, 17))
loss = torch.nn.functional.cross_entropy(m.forward(x[:, :-1]).reshape(-1, 256), x[:, 1:].reshape(-1))
loss.backward()
print(json.dumps({"tried": tried, "loaded": any(k == "grilly" or k.startswith("grilly.") for k in sys.modules),
                  "backend": V._detect_backend(), "ops": V._load_grilly_ops() is None}))
"""


def test_with_the_flag_a_build_forward_and_backward_never_import_grilly():
    env = {**os.environ, "CB_NO_GRILLY": "1", "PYTHONPATH": str(ROOT)}
    out = subprocess.run([sys.executable, "-c", CHILD], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-2000:]
    rec = json.loads(out.stdout.strip().splitlines()[-1])
    assert rec == {"tried": [], "loaded": False, "backend": "numpy", "ops": True}


def test_the_flag_is_read_where_the_facade_looks(monkeypatch):
    from cubbyllm.ops import vsa as V
    monkeypatch.setenv("CB_NO_GRILLY", "1")
    assert V.no_grilly() and V._detect_backend() == "numpy" and V._load_grilly_ops() is None
    monkeypatch.delenv("CB_NO_GRILLY")
    assert not V.no_grilly()
