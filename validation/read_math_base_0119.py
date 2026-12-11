"""Order 0119's comparison: the bare base (the 450M, no adapter, no helper, no VM) on the held set's arithmetic kinds
(arith_int, arith_dec, fraction, percent), 3-shot, greedy.

- **the shots:** three questions made by the set's own rules with a different seed (never held rows), each with its
  exact answer: `Question: <q>\\nAnswer: <a>\\n\\n` x 3, then `Question: <q>\\nAnswer:`.
- **the answer:** the first number (an integer, a decimal, or a/b) after "Answer:", up to a newline; none is a refusal.
  Right when it equals the gold exactly (a decimal is read exactly: 0.33 is not 1/3).

    python validation/read_math_base_0119.py --set validation/logs/math_set_0119.jsonl --ckpt <base .pt>
        --tokenizer <tokenizer.json> --out validation/logs/math_base_0119_<date>.json [--per-kind 100]

Wiring: STANDALONE (an experiment; order 0119).
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import time
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

__wiring__ = "STANDALONE"
KINDS = ("arith_int", "arith_dec", "fraction", "percent")
_ANS = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?)")


def shots(lang: str) -> str:
    from validation.builders.math_set_0119 import rows
    pool = [r for r in rows(3, 9119) if r["kind"] in ("arith_int", "fraction", "percent") and r["lang"] == "en"][:3]
    return "".join(f"Question: {r['q']}\nAnswer: {r['gold']}\n\n" for r in pool)


def answer_of(text: str) -> str | None:
    m = _ANS.match(text.split("\n")[0])
    return m.group(1).replace(",", ".").replace(" ", "") if m else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-kind", type=int, default=100)
    ap.add_argument("--new", type=int, default=16)
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(6)
    from tokenizers import Tokenizer
    from dev_read_torch import rows_ids, stepper_for
    from train_base import load_base
    tk = Tokenizer.from_file(a.tokenizer)
    eos = tk.token_to_id("</s>")
    dev = torch.device("cpu")
    model = load_base(a.ckpt, "cpu")
    stepper = stepper_for(model, dev)
    pre = shots("en")
    by = collections.defaultdict(list)
    for r in (json.loads(l) for l in open(a.set, encoding="utf-8")):
        if r["kind"] in KINDS and len(by[r["kind"]]) < a.per_kind:
            by[r["kind"]].append(r)
    out, cache, t0 = [], [], time.time()
    for kind in KINDS:
        for r in by[kind]:
            ids = tk.encode(f"{pre}Question: {r['q']}\nAnswer:").ids
            g = tk.decode(rows_ids(model, [ids], eos, a.new, 0.0, 0, dev, cache, stepper)[0])
            ans = answer_of(g)
            try:
                ok = ans is not None and F(ans) == F(r["gold"])
            except (ValueError, ZeroDivisionError):
                ok = False
            out.append({"id": r["id"], "kind": kind, "lang": r["lang"], "gold": r["gold"], "answer": ans,
                        "verdict": "right" if ok else ("refused" if ans is None else "wrong"), "text": g[:80]})
        print(kind, sum(1 for o in out if o["kind"] == kind and o["verdict"] == "right"), "/", len(by[kind]),
              f"{time.time() - t0:.0f}s", flush=True)
    summ = {k: dict(collections.Counter(o["verdict"] for o in out if o["kind"] == k)) for k in KINDS}
    Path(a.out).write_text(json.dumps({"summary": {"order": "0119", "arm": "bare base, 3-shot, greedy",
                                                   "shots": pre, "kinds": summ, "wall_s": round(time.time() - t0, 1)},
                                       "rows": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
