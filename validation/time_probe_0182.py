"""time_probe_0182 -- order 0182's ruling A (Cowork, 2026-12-31 00:47): the probe sets timed once on a checkpoint.

    python validation/time_probe_0182.py --ckpt <final.pt> --step <its step> --metrics <the run's metrics.jsonl> \\
        --out <probe.json> [--set validation/pod/probes_0182.json]

The rate phase runs it on the resume check's 60-step checkpoint at the approved shape, so the seconds are the card's
and the shape's; the outputs are a 60-step model's and say nothing. One probe first, untimed (the card's first
kernels), then the small set and the full set, each timed by ``gen_probe_0182.Probe`` as the trainer times it and
appended to the run's metrics as the trainer logs it, so the box's page shows them. ``--out`` gets the seconds, the
counts and the decode steps. The tokenizer is the trainer's (``CUBBY_SPM``); without one it stops, saying so.

Wired: STANDALONE (``validation/pod/kit_0182_probe.py`` runs it in the rate phase).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gen_probe_0182 as G  # noqa: E402

__wiring__ = "STANDALONE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", default=G.SET)
    a = ap.parse_args(argv)
    import torch
    import train_base as TB                      # reads its settings from the environment, as the trainer does
    enc, dec, v, _ = TB.vocab_sizes()
    if enc is None:
        raise SystemExit("no tokenizer (CUBBY_SPM): the probes need one")
    dev = TB.device()
    t0 = time.perf_counter()
    model = TB.load_base(a.ckpt, dev)
    load_s = time.perf_counter() - t0
    pr = G.Probe(a.set)

    def gen(texts):
        out = [t for _, t in TB.samples(model, dev, enc, dec, v, a.step, texts)]
        if dev.type == "cuda":
            torch.cuda.synchronize()
        return out
    gen([G.text(pr.small[0])])                   # untimed: the first kernels
    rows = []
    for which in ("small", "full"):
        pr.run(a.step, gen, rows.append, which)
    with open(a.metrics, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    secs = {r["set"]: r["gen_s"] for r in rows if "gen" in r}
    steps = {name: sum(len(enc(G.text(p))) + TB.GEN_TOKENS for p in ps) for name, ps in (("small", pr.small),
                                                                                         ("full", pr.full))}
    rec = {"order": "0182", "ckpt": os.path.basename(a.ckpt), "step": a.step, "small_s": secs["small"],
           "full_s": secs["full"], "small_n": len(pr.small), "full_n": len(pr.full), "decode_steps_at_most": steps,
           "new_tokens_each": TB.GEN_TOKENS, "load_s": round(load_s, 1), "device": str(dev)}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps(rec), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
