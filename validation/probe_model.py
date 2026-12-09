"""validation/probe_model.py -- the model a checkpoint names, for the probes (needle, era probe).

A ``train_base`` checkpoint (its meta has ``gen_basis``) is built by ``cubbyllm.model.build.build_model`` and gets
its router back, as ``train_base.restore`` does; an older flat-generator checkpoint keeps
``exp_needle_recall.build``. Before order 0109 (Cowork, 2026-12-09) both probes used the flat build only, and a
cubby_base checkpoint stopped on its first tensor (1024 vs 3072).

Wired: STANDALONE, imported by the probes (``exp_needle_recall.py``, ``era_probe_0109.py``).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"


def is_base(meta: dict) -> bool:
    """A ``train_base`` checkpoint: the basis generator's keys are in its meta."""
    return "gen_basis" in meta


def fresh_model(meta: dict, dev):
    """The untrained model ``meta`` describes, seed 0."""
    if is_base(meta):
        from cubbyllm.model.build import build_model
        return build_model(meta, dev)
    from exp_needle_recall import build
    return build(meta, dev)[0]


def load_model(ck: dict, dev):
    """The model of checkpoint dict ``ck`` with its weights (and router, when saved)."""
    import torch
    model = fresh_model(dict(ck["meta"]), dev)
    params = getattr(model, "full_params", None) or list(model.parameters())
    if is_base(ck["meta"]) and len(params) != len(ck["params"]):      # the flat path zips as it always did
        raise SystemExit(f"checkpoint has {len(ck['params'])} tensors, the model {len(params)}")
    with torch.no_grad():
        for p, s in zip(params, ck["params"]):
            p.copy_(s.to(p.device))
        for p, s in zip(model.context_source.parameters(), ck.get("router") or []):
            p.copy_(s.to(p.device))
    return model
