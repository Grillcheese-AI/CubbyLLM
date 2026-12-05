"""exp_scan_precision_0107 -- order 0107's second addition: the torch fallback's scan (``mingru._log_domain_scan``, float32)
against the exact recurrence h_t = a_t h_{t-1} + x_t in float64, at 1,024, 2,048, 4,096 and 16,384 tokens (CPU).

    python validation/exp_scan_precision_0107.py --ckpt <base450m_cont_final.pt> --cache <token_cache_base>
        [--out validation/logs/scan_precision_0107_<date>.json] [--threads 6]

Gates:
- ``random_init``: the mixer's pre-activations drawn N(0, 1), the retention's with its +1 bias (a fresh layer);
- ``random_uniform``: the retention drawn uniform over the mixer's whole range (0.001, 0.999), x_scan over (-1, 1);
- ``base450m_cont``: the gates each MinGRU layer of ``base450m_cont`` gives on 16,384 tokens of held-out English
  (the ``books`` shard's held-out tail of the cache), captured by a hook on each mixer's input (attention through
  ``CB_BANDED=1``, the same values as the dense path, so 16k tokens fit in memory).
The scan is causal, so the error over the first n positions of one 16,384-token run is the error a run of n gives.

Reported by length, the worst over layers (and the random draws): the largest absolute error of h, and the relative
error, the largest over positions of ||h_t - exact_t|| / ||exact_t|| (a vector norm per position: an element of h
near 0 makes an elementwise ratio meaningless). **The order's line:** a relative error above 1e-3 at 4,096 tokens
means the fallback changes; below it, nothing changes and these numbers are kept.

Wired: STANDALONE (order 0107's measure).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

__wiring__ = "STANDALONE"
LENGTHS = (1024, 2048, 4096, 16384)
LINE = 1e-3


def exact(x_scan, a):
    """The recurrence in float64, one step at a time. x_scan, a: (B, S, d) -> h (B, S, d) float64."""
    import torch
    x, a = x_scan.double(), a.double()
    h = torch.zeros_like(x[:, 0])
    out = torch.empty_like(x)
    for t in range(x.shape[1]):
        h = a[:, t] * h + x[:, t]
        out[:, t] = h
    return out


def errors(x_scan, a, lengths=LENGTHS) -> dict:
    """{length: {abs, rel}} for the float32 log-domain scan against the exact recurrence over the first n positions."""
    import torch
    from cubbyllm.model.backbone.mingru import _log_domain_scan
    got = _log_domain_scan(x_scan.float(), a.float()).double()
    ref = exact(x_scan, a)
    e = (got - ref)
    rel = e.norm(dim=-1) / ref.norm(dim=-1).clamp_min(1e-30)        # (B, S)
    out = {}
    for n in lengths:
        if n <= x_scan.shape[1]:
            out[n] = {"abs": float(e[:, :n].abs().max()), "rel": float(rel[:, :n].max()),
                      "h_max": float(ref[:, :n].abs().max())}
    return out


def worst(rows: list[dict]) -> dict:
    out = {}
    for r in rows:
        for n, v in r.items():
            w = out.setdefault(n, {"abs": 0.0, "rel": 0.0, "h_max": 0.0})
            for k in w:
                w[k] = max(w[k], v[k])
    return {str(n): out[n] for n in sorted(out)}


def random_gates(kind: str, d: int, seed: int):
    import torch
    g = torch.Generator().manual_seed(seed)
    S = max(LENGTHS)
    if kind == "random_init":
        zg, zv, zd = (torch.randn(1, S, d, generator=g) for _ in range(3))
        return torch.sigmoid(zg) * torch.tanh(zv), 0.001 + 0.998 * torch.sigmoid(zd + 1.0)
    return torch.rand(1, S, d, generator=g) * 2 - 1, 0.001 + 0.998 * torch.rand(1, S, d, generator=g)


def base_gates(ckpt: str, cache: str) -> list[dict]:
    import numpy as np
    import torch
    from cubbyllm.model.backbone.mingru import _MinGRUMixer
    from train_base import load_base
    os.environ["CB_BANDED"] = "1"
    model = load_base(ckpt, "cpu")
    hold = json.load(open(os.path.join(cache, "_holdout.json"), encoding="utf-8"))["books"]
    arr = np.memmap(os.path.join(cache, "books.u32"), dtype=np.uint32, mode="r")
    tail = np.asarray(arr[len(arr) - int(hold):len(arr) - int(hold) + max(LENGTHS)], dtype=np.int64)
    rows = []

    def hook(mod, args):
        x = args[0].float()
        x_scan = torch.sigmoid(mod.proj_g(x)) * torch.tanh(mod.proj_v(x))
        a = 0.001 + 0.998 * torch.sigmoid(mod.proj_d(x))
        rows.append(errors(x_scan, a))
        print(f"  layer {len(rows)}: {rows[-1]}", flush=True)

    hs = [m.register_forward_pre_hook(hook) for m in model.backbone.mix if isinstance(m, _MinGRUMixer)]
    with torch.no_grad():
        model._trunk(torch.from_numpy(tail)[None], None, None, None, None, None)
    for h in hs:
        h.remove()
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--d", type=int, default=256, help="the random draws' width")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"scan_precision_0107_{datetime.date.today().isoformat()}.json"))
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(a.threads)
    rep = {"order": "0107", "date": datetime.date.today().isoformat(), "line": {"length": 4096, "rel": LINE},
           "relative_error": "max over positions of ||h_t - exact_t||_2 / ||exact_t||_2", "torch": torch.__version__}
    for kind in ("random_init", "random_uniform"):
        rep[kind] = worst([errors(*random_gates(kind, a.d, s)) for s in (0, 1)])
        print(kind, rep[kind], flush=True)
    rows = base_gates(a.ckpt, a.cache)
    rep["base450m_cont"] = worst(rows)
    rep["base450m_cont_layers"] = len(rows)
    rep["base450m_cont_by_layer"] = [{str(n): v for n, v in r.items()} for r in rows]
    at = max(rep[k]["4096"]["rel"] for k in ("random_init", "random_uniform", "base450m_cont"))
    rep["decision"] = {"worst_rel_at_4096": at, "over_line": at > LINE,
                       "fallback": "changes to a chunked scan" if at > LINE else "unchanged"}
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print("base450m_cont", rep["base450m_cont"], "\ndecision", rep["decision"], "->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
