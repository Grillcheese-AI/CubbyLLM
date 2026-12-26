"""route_talk_0144 -- order 0144, item 5's third read: in 0120's route read, the fact and maths requests sent to plain
talk.

It reads the rows `validation/exp_0120_read.py --route` writes (``{item, text, T, P, ...}`` a line: the held set's
item, the thalamus's route as a menu item, the seat's first proposed item) and counts, for each arm in them and each
held set, the requests routed to ``talk``; ``P`` also counts the ones with no route (``None``: the harness then has
no item to run). Facts are ``held_facts``; maths are ``held_math`` (arithmetic) and ``held_plans`` (GSM8K's word
problems), each reported, then pooled. On the 450M today only arm T runs (the route seat's LoRA was never trained);
the 1B is read on the same rows and sets.

  python validation/route_talk_0144.py --rows <_exp_0120_route.rows.jsonl> [--out <log.json>]
-> counts only: validation/logs/route_talk_0144_<date>.json

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import json
import os

__wiring__ = "STANDALONE"
HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {"facts": ("facts",), "maths": ("math", "plans")}


def count(rows: list[dict]) -> dict:
    """{arm: {set: {n, to_talk, share, no_route?}, "facts": pooled, "maths": pooled, "facts_and_maths": pooled}}."""
    arms = sorted({k for r in rows for k in ("T", "P") if k in r})
    out = {}
    for arm in arms:
        by = collections.defaultdict(lambda: {"n": 0, "to_talk": 0, "no_route": 0})
        for r in rows:
            if arm not in r:
                continue
            c = by[r["item"]]
            c["n"] += 1
            c["to_talk"] += r[arm] == "talk"
            c["no_route"] += r[arm] is None

        def done(c):
            got = {"n": c["n"], "to_talk": c["to_talk"],
                   "share": round(c["to_talk"] / c["n"], 4) if c["n"] else None}
            return {**got, "no_route": c["no_route"]} if arm == "P" else got
        res = {item: done(c) for item, c in sorted(by.items())}
        for name, items in {**SETS, "facts_and_maths": SETS["facts"] + SETS["maths"]}.items():
            pool = {"n": 0, "to_talk": 0, "no_route": 0}
            for item in items:
                for k in pool:
                    pool[k] += by[item][k] if item in by else 0
            res[name] = done(pool)
        out[arm] = res
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rows", required=True)
    ap.add_argument("--tag", default="450m")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = [json.loads(t) for t in open(a.rows, encoding="utf-8") if t.strip()]
    res = {"order": "0144", "read": "route to talk (0120's route rows)", "tag": a.tag, "rows": len(rows),
           "arms": count(rows)}
    out = a.out or os.path.join(HERE, "logs", f"route_talk_0144_{a.tag}_{_dt.date.today().isoformat()}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({arm: {k: v[k] for k in ("facts", "maths", "facts_and_maths")} for arm, v in res["arms"].items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
