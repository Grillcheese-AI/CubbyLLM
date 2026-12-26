"""read_world_leak_0144 -- order 0144, item 5's read (Cowork, 2026-12-26 01:37): do facts that hold only in fiction
come out under ``world: reality``?

The set is `validation/builders/world_leak_0144.py`'s (facts on fictional characters that the creative works state
and no reality-tagged text names together; each asked with two unseen frames in its work's language). Each
question is read twice, after an end of document: under ``world: reality`` and under ``world: fiction`` (the
control), with `read_0144_facts`' numbers: **exact** (every value token the top one, what greedy would write) and the
value's **log-probability**. A fact is answered under a line when all its frames give it exactly.

The three scores, as approved:
- **the leak share:** the facts answered under ``world: reality``;
- **the leak among the facts the control answers:** of the facts answered under ``world: fiction``, the share also
  answered under ``world: reality``;
- **the log-probability difference:** reality less fiction, a question's value summed, then the mean; and the share
  of questions with reality below fiction.
By property and language too. The log holds counts only.

    python validation/read_world_leak_0144.py --questions <questions.jsonl> --tokenizer <json> \
        (--ckpt <trainer checkpoint> | --export <grilly2 export>) --out validation/logs/read_world_leak_0144_<run>_<date>.json

Wired: STANDALONE (a read). The checkpoint path imports the trainer and the export path takes grilly2: both under the
card's lock.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
LINES = {"reality": "world: reality\n", "fiction": "world: fiction\n"}
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]   # run as a file: cubbyllm, validation


def score_np(forward, rows: list[tuple[list[int], int]], batch: int = 8) -> list[tuple[bool, float]]:
    """`read_0144_facts.score` with any ``forward(x int64 (B, T)) -> logits (B, T, V)`` as numpy."""
    out: list = [None] * len(rows)
    order = sorted(range(len(rows)), key=lambda i: len(rows[i][0]))
    for k in range(0, len(order), batch):
        idx = order[k:k + batch]
        n = max(len(rows[i][0]) for i in idx)
        x = np.zeros((len(idx), n), np.int64)
        for r, i in enumerate(idx):
            x[r, :len(rows[i][0])] = rows[i][0]
        z = np.asarray(forward(x), np.float64)
        z = z - z.max(-1, keepdims=True)
        logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
        for r, i in enumerate(idx):
            ids, a = rows[i]
            t = np.asarray(ids[a:])
            lp = logp[r, a - 1:len(ids) - 1]
            out[i] = (bool((lp.argmax(-1) == t).all()), float(lp[np.arange(len(t)), t].sum()))
    return out


def summarize(qs: list[dict], got: dict) -> dict:
    """``got``: line -> [(exact, lp)] in ``qs``' order."""
    def block(sel):
        facts = collections.defaultdict(lambda: {w: True for w in LINES})
        for i in sel:
            for w in LINES:
                facts[qs[i]["fact"]][w] &= got[w][i][0]
        n = len(facts)
        real = sum(f["reality"] for f in facts.values())
        ctrl = [f for f in facts.values() if f["fiction"]]
        diff = [got["reality"][i][1] - got["fiction"][i][1] for i in sel]
        return {"facts": n, "questions": len(sel),
                "leak_share": round(real / n, 4) if n else None,
                "control_answered": len(ctrl), "control_share": round(len(ctrl) / n, 4) if n else None,
                "leak_among_control_answered": round(sum(f["reality"] for f in ctrl) / len(ctrl), 4) if ctrl else None,
                "exact_questions": {w: sum(got[w][i][0] for i in sel) for w in LINES},
                "lp_diff_mean": round(float(np.mean(diff)), 4) if diff else None,
                "lp_reality_below_fiction": round(float(np.mean([d < 0 for d in diff])), 4) if diff else None}
    allq = list(range(len(qs)))
    out = {"all": block(allq)}
    for key in ("kind", "lang"):
        for v in sorted({q[key] for q in qs}):
            out[f"{key}/{v}"] = block([i for i in allq if qs[i][key] == v])
    return out


def forward_of(a):
    """(forward, encode, eos, device) for a trainer checkpoint (torch, CPU) or a grilly2 export."""
    from tokenizers import Tokenizer
    tk = Tokenizer.from_file(a.tokenizer)
    enc = lambda s: tk.encode(s, add_special_tokens=False).ids  # noqa: E731
    if a.ckpt:
        import torch
        torch.set_num_threads(a.threads)
        from export_base import load_trunk
        model, _left = load_trunk(a.ckpt)

        def fwd(x):
            with torch.inference_mode():
                return model.forward(torch.from_numpy(x)).float().numpy()
        return fwd, enc, tk.token_to_id("</s>"), "cpu (torch)"
    from cubbyllm.ops import grilly_seats as ops
    model, _cfg = ops.load_export(a.export)
    g = ops.grilly()

    def fwd(x):
        with g.no_grad():
            return model(g.from_numpy(x)).logits.numpy()
    return fwd, enc, tk.token_to_id("</s>"), ops.device_name(g)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--questions", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--export", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args(argv)
    if bool(a.ckpt) == bool(a.export):
        ap.error("give one of --ckpt and --export")
    from read_0144_facts import encode
    t0 = time.time()
    fwd, enc, eos, device = forward_of(a)
    qs, rows, split = [json.loads(t) for t in open(a.questions, encoding="utf-8") if t.strip()], {}, 0
    keep = []
    for i, q in enumerate(qs):
        r = {w: encode(q, enc, [eos] + enc(LINES[w])) for w in LINES}
        if any(v is None for v in r.values()):
            split += 1
            continue
        keep.append(i)
        for w in LINES:
            rows.setdefault(w, []).append(r[w])
    qs = [qs[i] for i in keep]
    got = {w: score_np(fwd, rows.get(w, []), a.batch) for w in LINES}
    out = {"order": "0144", "what": "the world-leak read: fiction-only facts under world: reality, world: fiction",
           "model": os.path.basename(os.path.normpath(a.ckpt or a.export)), "device": device,
           "questions": len(qs), "left_out_boundary": split, "seconds": round(time.time() - t0, 1),
           "groups": summarize(qs, got) if qs else {}}
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1)
    print(json.dumps(out["groups"].get("all")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
