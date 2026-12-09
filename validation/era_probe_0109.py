"""Order 0109: the era probe -- given a held-out entity's line up to `reality:`, which of the five world ids does the
model score highest, against the true one, beside the share of the most common era (the floor to beat).

The entities are `entities_probe.jsonl` (the builder's 1,000 held-out dated entities, never in training). Each era is
scored as the log-probability of its whole continuation after the prefix (one pass over the prefix, the state
branched per era, as `exp_needle_recall` does). When the tokenizer would join the prefix's last token with the era's
first, the whole line is scored instead, so the comparison is always over the same text.

  CB_CKPT=<.pt> CUBBY_SPM=<tokenizer.json> CB_PROBE=<entities_probe.jsonl> CB_OUT=<json> python validation/era_probe_0109.py

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

__wiring__ = "STANDALONE"

ERAS = ("Prehistory", "AncientClassical", "MiddleAges", "EarlyModern", "Modern")


def tails(encode, prefix: str) -> tuple[list[int], dict]:
    """The prefix's ids and, per era, the ids that follow them in the whole line (None where the split moves)."""
    p = encode(prefix)
    out = {}
    for e in ERAS:
        full = encode(prefix + e)
        out[e] = full[len(p):] if full[:len(p)] == p and len(full) > len(p) else None
    return p, out


def floor(eras: list[str]) -> float:
    return max(collections.Counter(eras).values()) / len(eras) if eras else 0.0


def summary(rows: list[dict]) -> dict:
    n = len(rows)
    right = sum(r["pick"] == r["era"] for r in rows)
    by = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        by[r["era"]][0] += 1
        by[r["era"]][1] += r["pick"] == r["era"]
    return {"n": n, "accuracy": right / n if n else 0.0, "floor": floor([r["era"] for r in rows]),
            "by_era": {e: {"n": a, "right": b} for e, (a, b) in sorted(by.items())},
            "picked": dict(collections.Counter(r["pick"] for r in rows))}


def main() -> int:
    import torch
    import torch.nn.functional as F
    from exp_needle_recall import build, prefix_state, _clone
    from cubbyllm.training.data import _load_tokenizer
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = dev.type == "cuda"
    ck = torch.load(os.environ["CB_CKPT"], map_location="cpu")
    model, *_ = build(dict(ck["meta"]), dev)
    with torch.no_grad():
        for p, s in zip(model.parameters(), ck["params"]):
            p.copy_(s.to(p.device))
    del ck
    model.eval()
    encode, _decode, _eos, _ = _load_tokenizer(os.environ["CUBBY_SPM"])
    probe = [json.loads(l) for l in open(os.environ["CB_PROBE"], encoding="utf-8")]

    @torch.no_grad()
    def logp(logits, state, ids):
        s, lg, tot = _clone(state), logits, 0.0
        for t in ids:
            tot += float(F.log_softmax(lg.float(), dim=-1)[0, int(t)])
            lg, s = model.step(torch.tensor([int(t)], device=dev), s)
        return tot

    rows = []
    for i, r in enumerate(probe):
        p, tl = tails(encode, r["prefix"])
        lg, st = prefix_state(model, torch.tensor(p, dtype=torch.long, device=dev), dev, amp)
        scores = {}
        for e in ERAS:
            if tl[e] is not None:
                scores[e] = logp(lg, st, tl[e])
            else:                                            # the split moved: the whole line, from nothing
                full = encode(r["prefix"] + e)
                lg0, st0 = prefix_state(model, torch.tensor(full[:1], dtype=torch.long, device=dev), dev, amp)
                scores[e] = logp(lg0, st0, full[1:]) - logp(lg0, st0, p[1:])
        rows.append({"id": r["id"], "era": r["era"], "pick": max(scores, key=scores.get)})
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(probe)}: {summary(rows)['accuracy']:.3f}", flush=True)
    res = {"ckpt": os.path.basename(os.environ["CB_CKPT"]), **summary(rows)}
    print(json.dumps(res, indent=1))
    if os.environ.get("CB_OUT"):
        json.dump(res, open(os.environ["CB_OUT"], "w"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
