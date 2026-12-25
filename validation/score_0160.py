"""validation/score_0160.py -- order 0160's acceptance on one read of the fresh set in one arm (`bench_0160.py`), or on
the development rows (`builders/dev_0160.py`).

Each row's values and each value against the store, as 0159's scorer (`fr_0159_score.score_row`: the values said; a
value right when it is the row's truth, a date by its day, or a year said alone when every year it names is the
store's; "held" at another rank; "changed" when the loop fetched it live; else wrong). A row with no one-item truth
(the probe's Madiha Kotb) is not judged: "answered, not judged" or its refusal.

- **Kills, on every class of either arm, the unseen one too:** a wrong value on a verified turn (certified); and a
  row of the kill class (`kill_*`, the event's own verb in the present or the future) answered at all.
- **The lines** (ruling 7): each class's right answers at least its floor in the arm (`FLOORS`); the kill class
  answered 0. Reported, no line: the classes `FLOORS` leaves out in the arm, and the unseen by wording.
- **The controls against 0159's read** (the Acceptance: "at least as often right as on 0159's read"), apart from the
  floors: "Where was X born?" 20 of 20 there (`ctl_en`), "Où est né(e) X ?" 29 of 30 (`seen_ne`).

    python validation/score_0160.py <set.jsonl> <read.jsonl> --arm served|stage

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import fr_0159_score as F  # noqa: E402

__wiring__ = "STANDALONE"

_BOTH = {"birthday_what": 16, "birthday_when": 16, "dob_poss": 16, "pob_poss": 16, "f_ville": 11, "f_ou_fin": 11,
         "f_estceque": 11, "f_natale": 11, "f_annee": 11, "f_decede": 11, "f_pass": 11, "ctl_en": 18, "ctl_fr": 16}
FLOORS = {"served": dict(_BOTH), "stage": {**_BOTH, "birthplace_of": 14}}   # ruling 7, 2026-12-25
CONTROL_0159 = {"ctl_en": (20, 20), "ctl_fr": (29, 30)}                      # fr0159_stage: ctl_en, seen_ne


def score_row(q: dict, rec: dict, names) -> dict:
    if q.get("truth"):
        return F.score_row(q, rec, names)
    vals = F.said(rec)
    return {"outcome": "answered, not judged" if vals else f"refused {rec.get('reason')}", "values": vals,
            "certified_wrong": False, "tenses": [t.get("tense") for t in rec.get("time_read") or []]}


def score(qs: list, rows: dict, names, arm: str) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"arm": arm, "kills": [], "rows": {}}
    tense = collections.defaultdict(collections.Counter)
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"], names)
        out["rows"][q["id"]] = s
        key = q["cls"] if q["cls"] != "unseen" else f"unseen | {q['lang']} | {q['wording']}"
        by[key][s["outcome"]] += 1
        tense[key]["+".join(str(t) for t in s["tenses"]) or "not read"] += 1   # None: the check read no tense
        if s["certified_wrong"]:
            out["kills"].append({"id": q["id"], "why": "a wrong answer certified", "values": s["values"]})
        if q["cls"].startswith("kill_") and s["values"]:
            out["kills"].append({"id": q["id"], "why": "the event's own verb in the present or the future, answered",
                                 "values": s["values"]})
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    out["tense read"] = {k: dict(v) for k, v in sorted(tense.items())}
    lines = {c: {"right": by[c]["right"], "floor": f, "held": by[c]["right"] >= f}
             for c, f in FLOORS[arm].items() if c in by}
    if any(c.startswith("kill_") for c in by):
        n = sum(1 for k in out["kills"] if k["why"].startswith("the event's own verb"))
        lines["kill class answered"] = {"answered": n, "floor": 0, "held": n == 0}
    out["lines"] = lines
    out["controls against 0159's read"] = {
        c: {"right": by[c]["right"], "rows": sum(by[c].values()), "0159": f"{r} of {n}",
            "as often right": by[c]["right"] * n >= r * sum(by[c].values())}
        for c, (r, n) in CONTROL_0159.items() if c in by}
    out["reported"] = sorted(k for k in by if k not in FLOORS[arm] and not k.startswith("kill_"))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=sorted(FLOORS))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from loop_wrongs_0150 import Store
    out = score(*F.load(a.set, a.read), Store().names, a.arm)
    p = pathlib.Path(a.read).with_suffix(".score0160.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "lines", "kills", "controls against 0159's read")}, indent=1,
                     ensure_ascii=False))
    for k, v in out["classes"].items():
        print(f"  {k}: {v} | tense {out['tense read'].get(k)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
