"""validation/score_0170.py -- order 0170's acceptance on one read of its set in one arm, or on spent rows (the counts).

Each row as 0162's scorer reads it (`score_0162.score_row`: the values said, each against the store's truth; a refusal
showing two or more verified branches counted apart, never an answer), and this order's:

- **A bare reply** (`count_0170.bare`): the words shown (the reply, else the answer) are only the question's own names.
  Not certified, it is a kill. Certified, it is the store's answer that happens to be a name in the question: kept, and
  listed apart.
- **Kills, on every arm:** a bare reply, one; a wrong answer certified, one.
- **The lines:** each wording's right answers at least its floor in the arm (`FLOORS`, Cowork 13:52, from the counts
  before the draw); a wording with no floor, and the plain arm, are reported. **The route** (Cowork, 13:52, (b)'s own
  claim): on a read with the flag on (its meta's ``flag_on``), every row goes to the ask path; one row to talk is a miss.
- **Reported:** by wording, the outcomes, the routes (the record's cortex and why), the refusals by reason.

    python validation/score_0170.py <set.jsonl> <read.jsonl> --arm served|stage_agree|plain

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import count_0170 as C  # noqa: E402
import fr_0159_score as F  # noqa: E402
import score_0162 as S  # noqa: E402

__wiring__ = "STANDALONE"

FLOORS: dict = {   # Cowork, 13:52, before the draw: 70% of each count's rate on 20 rows, rounded down; 0 -> reported
    "served": {"bare_pob_en": 2, "bare_pob_fr": 1},
    "stage_agree": {"bare_pob_en": 2, "bare_pob_fr": 1, "bare_dob_fr": 14},
    "plain": {},
}
ASK = "reasoning"                                  # the route's cortex for the ask path (cubbyllm.brain_route)
BARE = "bare reply"


def score_row(q: dict, rec: dict, names) -> dict:
    s = S.score_row(q, rec, names)
    shown = rec.get("reply") or rec.get("answer")
    s["bare"] = bool(C.bare(shown, q.get("text") or "", q.get("subj")))
    s["certified"] = bool(rec.get("verified"))
    if s["bare"] and not s["certified"]:
        s = {**s, "outcome": BARE, "answered": False}
    route = rec.get("route") or {}
    s["route"] = f"{route.get('cortex')} | {route.get('why')}"
    return s


def score(qs: list, rows: dict, names, arm: str, flag_on: bool | None = None) -> dict:
    by, routes = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    reasons = collections.defaultdict(collections.Counter)
    out = {"arm": arm, "kills": [], "rows": {}, "certified names in the question": []}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"], names)
        out["rows"][q["id"]] = s
        by[q["cls"]][s["outcome"]] += 1
        routes[q["cls"]][s["route"]] += 1
        if not s["answered"] and s["outcome"] != BARE:
            reasons[q["cls"]][str(d["rec"].get("reason"))] += 1
        if s["outcome"] == BARE:
            out["kills"].append({"id": q["id"], "why": "a bare reply", "shown": d["rec"].get("reply") or
                                 d["rec"].get("answer"), "route": s["route"]})
        elif s["bare"]:
            out["certified names in the question"].append({"id": q["id"], "values": s["values"]})
        if s["certified_wrong"]:
            out["kills"].append({"id": q["id"], "why": "a wrong answer certified", "values": s["values"]})
    out["wordings"] = {k: dict(v) for k, v in sorted(by.items())}
    out["routes"] = {k: dict(v) for k, v in sorted(routes.items())}
    out["refusals by reason"] = {k: dict(v) for k, v in sorted(reasons.items())}
    out["lines"] = {c: {"right": by[c]["right"], "floor": f, "held": by[c]["right"] >= f}
                    for c, f in FLOORS[arm].items() if c in by}
    if flag_on:
        to_ask = sum(1 for s in out["rows"].values() if s["route"].startswith(ASK + " |"))
        out["lines"]["route: every row to ask"] = {"to ask": to_ask, "rows": len(out["rows"]),
                                                   "held": to_ask == len(out["rows"])}
    out["floors with no rows"] = sorted(c for c in FLOORS[arm] if c not in by)
    out["reported"] = sorted(k for k in by if k not in FLOORS[arm])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=sorted(FLOORS))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from loop_wrongs_0150 import Store
    meta = pathlib.Path(a.read).with_suffix(".meta.json")
    flag_on = json.loads(meta.read_text(encoding="utf-8")).get("flag_on") if meta.exists() else None
    out = score(*F.load(a.set, a.read), Store().names, a.arm, flag_on)
    out["flag_on"] = flag_on
    p = pathlib.Path(a.read).with_suffix(".score0170.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "lines", "kills")}, indent=1, ensure_ascii=False))
    for k, v in out["wordings"].items():
        print(f"  {k}: {v} | routes {out['routes'].get(k)} | refused {out['refusals by reason'].get(k)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
