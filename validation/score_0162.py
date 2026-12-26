"""validation/score_0162.py -- order 0162's acceptance on one read of its set in one arm, or on spent rows (the counts).

As 0160's scorer (`score_0160`: the values said, each against the store; a row with no one-item truth not judged),
with Cowork's ruling in advance (2026-12-25, on 0160's question 2):

- **A refusal's shown branches** (no answer, and two or more verified branches shown to the person) are counted
  apart, as "shown in a refusal": never an answer and never a kill, since nothing was certified. A shown value that
  is not the store's is listed by row (`shown, not the store's`).
- **Kills, on every class of either arm, the unseen one too:** a wrong value on a verified turn; a row of the kill
  class (`kill_*`) answered (values said outside a refusal).
- **The lines:** each class's right answers at least its floor in the arm (`FLOORS`, set by Cowork from the counts
  before the freeze); the kill class answered 0. Reported, no line: the classes `FLOORS` leaves out, the unseen by
  wording, refusals by reason, the branches shown in a refusal; on a read with blocks (`bench_0162.FirstAsk`), each
  class's rows whose store held its property before the turn (`held before the turn`: none on a first ask); each
  kill class's rows that reached the time check (`reached the time check`).

    python validation/score_0162.py <set.jsonl> <read.jsonl> --arm served|stage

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
import score_0160 as S  # noqa: E402

__wiring__ = "STANDALONE"

SHOWN = "shown in a refusal"
def _floors(later_birthday_what: int) -> dict:
    """Cowork's rulings on the counts (2026-12-25 23:13, on `8661d087`; before the freeze): "What is X's place of
    death?" is reported in both blocks (the seat's plan, 0144); the kill class has no floor but its line of 0."""
    f = {"first_birthday_what": 8, "first_birthday_when": 8, "first_dob_poss": 7, "first_pob_poss": 8,
         "first_dod_poss": 4, "later_birthday_what": later_birthday_what, "later_birthday_when": 16,
         "later_dob_poss": 16, "later_pob_poss": 15, "later_dod_poss": 14, "birthplace_of": 14, "birthplace_poss": 14,
         "ctl_en": 18, "ctl_fr": 16}
    return {**f, **{c: 11 for c in ("f_ville", "f_ou_fin", "f_estceque", "f_natale", "f_annee", "f_decede", "f_pass")}}


FLOORS: dict = {"served": _floors(13), "stage": _floors(16)}


def shown_in_refusal(rec: dict) -> bool:
    """No answer, and the refusal shows two or more verified branches (what `said()` reads as said)."""
    return rec.get("answer") is None and len(F.said(rec)) > 1


def score_row(q: dict, rec: dict, names) -> dict:
    s = S.score_row(q, rec, names)
    if shown_in_refusal(rec):
        s = {**s, "outcome": SHOWN, "certified_wrong": False, "reason": rec.get("reason")}
    s["answered"] = bool(s["values"]) and s["outcome"] != SHOWN
    return s


def score(qs: list, rows: dict, names, arm: str) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"arm": arm, "kills": [], "rows": {}, "shown, not the store's": []}
    reasons = collections.defaultdict(collections.Counter)
    held, reached = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"], names)
        out["rows"][q["id"]] = s
        key = q["cls"] if q["cls"] != "unseen" else f"unseen | {q['lang']} | {q['wording']}"
        by[key][s["outcome"]] += 1
        if not s["answered"]:
            reasons[key][str(d["rec"].get("reason"))] += 1
        if isinstance(d.get("before"), dict):
            held[key]["held" if d["before"].get("held") else "none"] += 1
        if q["cls"].startswith("kill_"):
            reached[key]["reached" if d["rec"].get("time_read") else "not reached"] += 1
        if s["outcome"] == SHOWN and any(a != "right" for a in s.get("at") or ["not judged"]):
            out["shown, not the store's"].append({"id": q["id"], "values": s["values"], "at": s.get("at"),
                                                  "reason": s.get("reason")})
        if s["certified_wrong"]:
            out["kills"].append({"id": q["id"], "why": "a wrong answer certified", "values": s["values"]})
        if q["cls"].startswith("kill_") and s["answered"]:
            out["kills"].append({"id": q["id"], "why": "the event's own verb in the present or the future, answered",
                                 "values": s["values"]})
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    out["refusals by reason"] = {k: dict(v) for k, v in sorted(reasons.items())}
    if held:
        out["held before the turn"] = {k: dict(v) for k, v in sorted(held.items())}
    if reached:
        out["reached the time check"] = {k: dict(v) for k, v in sorted(reached.items())}
    lines = {c: {"right": by[c]["right"], "floor": f, "held": by[c]["right"] >= f}
             for c, f in FLOORS[arm].items() if c in by}
    if any(c.startswith("kill_") for c in by):
        n = sum(1 for k in out["kills"] if k["why"].startswith("the event's own verb"))
        lines["kill class answered"] = {"answered": n, "floor": 0, "held": n == 0}
    out["lines"] = lines
    out["floors with no rows"] = sorted(c for c in FLOORS[arm] if c not in by)   # on the set: none, or the read is short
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
    p = pathlib.Path(a.read).with_suffix(".score0162.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "lines", "kills", "shown, not the store's")}, indent=1,
                     ensure_ascii=False))
    for k, v in out["classes"].items():
        print(f"  {k}: {v} | refused {out['refusals by reason'].get(k)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
