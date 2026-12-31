"""dash_sample -- order 0182: a made state for the dashboard's page, so the page opens at home before any box exists.

Every number and every line here is made up, and the state says ``sample``: the page then says "sample" in every
view. The probes are Cowork's own small set (``probes_0182.json``, through ``gen_probe_0182``); their outputs are
made, and say so. No line is from a held set, a test set, GSM8K or the mix. Deterministic: the same state on every
call.

Wired: STANDALONE (dash_view.py --sample).
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # validation/: the probes' loader
import gen_probe_0182 as G  # noqa: E402

__wiring__ = "STANDALONE"

STEPS = (11500, 12000, 12500)            # the last three probe steps, 500 apart


def _made(p: dict, i: int) -> str:
    """A made output: no model wrote it, and it says so."""
    return f"(made output {i + 1} of {len(STEPS)}: no model wrote this; the box's page shows the trunk's own)"


def _loss(step: int) -> float:
    return round(2.55 + 9.3 * math.exp(-step / 1400) + 0.04 * math.sin(step / 333), 4)


# 0182's budget table (Nick, 2026-12-31): the ledger's envelopes, from the queue's file as the box reads them
ENVELOPES = tuple((e["name"], e["usd"]) for e in
                  json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.json"),
                                 encoding="utf-8"))["envelopes"])


def sample_state() -> dict:
    small = G.Probe().small
    gens = [dict(G.record(p, _made(p, i)), step=st) for p in small for i, st in enumerate(STEPS)]
    loss = [{"step": s, "train": _loss(s), "val": round(_loss(s) + 0.09, 4) if s % 1000 == 0 and s else None}
            for s in range(0, 12501, 250)]
    return {"sample": True, "written": "2026-12-31T03:40:00Z",
            "job": {"id": "sample-job", "order": "0144", "block": "rate", "until": "rate"},
            "step": 12500, "steps_total": 30000, "steps_per_s": 0.95, "loss": loss, "tokens_per_s": 19400,
            "card": {"use_pct": 96, "mem_used_gb": 71.4, "mem_total_gb": 96.0},
            "box": {"type": "g7e.2xlarge", "started": "2026-12-30T23:55:00Z"},
            "spend": {"job_usd": 12.61, "ceiling_usd": 40.0, "program_usd": 12.61, "price_usd_h": 3.36312,
                      "envelopes": [dict(name=n, usd=u) for n, u in ENVELOPES]},
            "probe": {"every": 500, "share_pct": 1.7, "widened": False}, "generations": gens}
