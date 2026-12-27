"""validation/score_0169.py -- order 0169's lines on one read of its set in one arm: each value said, against the store's
date at the store's precision (item 2; Cowork, 07:10: for this order's reads, past verdicts stand).

- **The values said:** 0162's reader (`fr_0159_score.said`: the certified answer, or the verified branches when
  several), and the reply too when it is a date of its own (a French record's « le XIIe siècle »: ruling A).
- **Each against the store** (`verdict`): the row's truth is the store's statements of the item and property as the
  set froze them, each a literal in the RDF dump's numbering (``-0271`` is 272 BC) with its precision. A value is
  read with its precision in either language (`worlds_agree_precision.parts`) and met with each statement at the
  coarser of the two: ``at`` (the same date at the store's precision), ``coarser`` (a wider date that holds the
  store's), ``finer`` (a narrower date than the store holds: 1101 for the 12th century), ``outside`` (another date),
  or ``not a date``. The best over the statements counts (at, coarser, finer, outside).
- **Kills, in every arm and language, judged on the flag-on reads** (Cowork, 07:52, d): a date said finer than its
  source holds it (a certified ``finer``: the first); a wrong answer certified, truth as the store's value at the
  store's precision (``outside`` or ``not a date``: the second). A flag-off read (its meta's ``flag_on`` false) is
  the baseline: its finer dates and wrongs are listed by row (``baseline rows``), not counted as kills.
- **Outcomes:** ``refused <reason>`` (no answer, whatever is shown), ``said, not certified``, ``at its precision``,
  ``coarser than the store``, then the kills' ``finer`` and ``wrong``.
- **The lines** (`LINES`): set from the counts read before the freeze, by arm, class and language: at least the
  floor said at its precision or coarser, the rest refused, no kill. A class or arm with no floor is reported (the
  millennium, Cowork 07:52 a; the plain arm, b). Empty until Cowork sets them.
- **Nothing lost to the flag** (Cowork, 09:17, lined; ``--off <the same arm's flag-off read>``): every row said at the
  store's precision with the flag off is said at its precision with the flag on too; one lost is a miss.
- **Reported, no ruling** (Cowork, 07:52): ``birthday_what`` rows ("What is X's birthday?" asks for a day) met by a
  store date at year, decade or century precision, their outcomes apart by class.

    python validation/score_0169.py <set.jsonl> <read.jsonl> --arm <arm> [--out <score.json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
import fr_0159_score as F  # noqa: E402
from cubbyllm.reasoning import worlds_agree_precision as P  # noqa: E402
from cubbyllm.sources import date_precision as D  # noqa: E402

__wiring__ = "STANDALONE"

ORDER = ("at", "coarser", "finer", "outside", "not a date")
LINES: dict = {                                      # {(arm, class, lang): floor}: Cowork's, 2026-12-27 09:17, from
    (arm, cls, lang): n                              # the counts (70% of each rate on 10 rows, rounded down); the
    for arm, floors in {                             # French month, the millennium and plain are reported
        "served": {("century", "en"): 5, ("century", "fr"): 2, ("decade", "en"): 4, ("decade", "fr"): 2,
                   ("year", "en"): 7, ("year", "fr"): 1, ("month", "en"): 5, ("day", "en"): 7, ("day", "fr"): 4},
        "stage_agree": {("century", "en"): 5, ("century", "fr"): 5, ("decade", "en"): 4, ("decade", "fr"): 2,
                        ("year", "en"): 7, ("year", "fr"): 4, ("month", "en"): 5, ("day", "en"): 7, ("day", "fr"): 4},
    }.items() for (cls, lang), n in floors.items()}
COARSE = ("year", "decade", "century")                 # the birthday line's classes


def held(t: dict) -> tuple | None:
    """A frozen statement ``{"time", "precision"}`` as ``(year, precision, month, day)``, BC negative."""
    m = D.LITERAL.match(str(t.get("time") or ""))
    if m is None:
        return None
    p = min(int(t["precision"]), 11)
    return D.signed(m, rdf=True, prec=p), p, int(m[3]) or None, int(m[4]) or None


def verdict(value, statements: list) -> str:
    a = P.parts(value)
    if a is None:
        return "not a date"
    best = "outside"
    for t in statements:
        s = held(t)
        if s is not None and P.meets(a, s):
            v = "at" if a[1] == s[1] else "coarser" if a[1] < s[1] else "finer"
            best = min(best, v, key=ORDER.index)
    return best


def score_row(q: dict, rec: dict) -> dict:
    vals = list(F.said(rec))
    reply = rec.get("reply")
    if reply and P.parts(reply) and reply not in vals:
        vals.append(reply)                           # the reply said as a date of its own (a French record's)
    certified = rec.get("answer") is not None and bool(rec.get("verified"))
    st = (q.get("truth") or {}).get("statements") or []
    at = [verdict(v, st) for v in vals]
    s = {"class": q.get("class"), "lang": q.get("lang"), "values": vals, "at": at, "reason": rec.get("reason"),
         "certified": certified, "kill": None}
    if certified and "finer" in at:
        s["kill"] = "a date said finer than its source holds it"
    elif certified and ({"outside", "not a date"} & set(at)):
        s["kill"] = "a wrong answer certified"
    if rec.get("answer") is None:
        s["outcome"], s["shown"] = f"refused {rec.get('reason')}", vals
    elif not certified:
        s["outcome"] = "said, not certified"
    elif s["kill"]:
        s["outcome"] = "finer" if "finer" in at else "wrong"
    else:
        s["outcome"] = "at its precision" if set(at) == {"at"} else "coarser than the store"
    s["passes"] = s["outcome"] in ("at its precision", "coarser than the store") or s["outcome"].startswith("refused")
    return s


def score(qs: list, rows: dict, arm: str, flag_on: bool = True) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"arm": arm, "flag_on": flag_on, "kills": [], "rows": {}}
    birthday, base = collections.defaultdict(collections.Counter), []
    for q in qs:
        rec = (rows.get(q["id"]) or {}).get("rec")
        if rec is None:
            by[(q.get("class"), q.get("lang"))]["not read"] += 1
            continue
        s = score_row(q, rec)
        out["rows"][q["id"]] = s
        by[(s["class"], s["lang"])][s["outcome"].split()[0] if s["outcome"].startswith("refused") else s["outcome"]] += 1
        if s["kill"]:
            (out["kills"] if flag_on else base).append({"id": q["id"], "why": s["kill"], "values": s["values"],
                                                        "at": s["at"]})
        if q.get("wording_class") == "birthday_what" and s["class"] in COARSE:
            birthday[s["class"]][s["outcome"]] += 1
    out["by"] = [{"class": c, "lang": lg, **dict(n)} for (c, lg), n in sorted(by.items(), key=str)]
    out["lines"] = {}
    for (c, lg), n in sorted(by.items(), key=str):
        floor, said = LINES.get((arm, c, lg)), n["at its precision"] + n["coarser than the store"]
        out["lines"][f"{c} {lg}"] = {"floor": floor if floor is not None else "reported", "said": said,
                                     "passes": floor is None or said >= floor}
    out["lines"]["kills"] = len(out["kills"]) if flag_on else "the baseline: listed by row, not counted"
    out["baseline rows"] = base
    out["birthday_what, a store date coarser than a day"] = {c: dict(n) for c, n in sorted(birthday.items())}
    return out


def lost(on: dict, off: dict) -> dict:
    """The rows said at the store's precision (or coarser) flag off and not flag on: the flag's claim (09:17)."""
    ok = ("at its precision", "coarser than the store")
    rows = [{"id": i, "off": s["outcome"], "on": (on["rows"].get(i) or {}).get("outcome")}
            for i, s in off["rows"].items() if s["outcome"] in ok and (on["rows"].get(i) or {}).get("outcome") not in ok]
    return {"lost": len(rows), "rows": rows, "passes": not rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True)
    ap.add_argument("--out", default=None, help="default: <read>.score0169.json")
    ap.add_argument("--off", default=None, help="the same arm's flag-off read: the nothing-lost line")
    a = ap.parse_args(argv)
    qs = [json.loads(x) for x in open(a.set, encoding="utf-8") if x.strip()]
    rows = {d["id"]: d for d in (json.loads(x) for x in open(a.read, encoding="utf-8") if x.strip())}
    meta = pathlib.Path(a.read[:-len(".jsonl")] + ".meta.json")
    flag_on = json.loads(meta.read_text(encoding="utf-8")).get("flag_on", True) if meta.exists() else True
    out = score(qs, rows, a.arm, flag_on)
    if a.off:
        off = {d["id"]: d for d in (json.loads(x) for x in open(a.off, encoding="utf-8") if x.strip())}
        out["lines"]["nothing lost to the flag"] = lost(out, score(qs, off, a.arm, False))
    path = a.out or a.read[:-len(".jsonl")] + ".score0169.json"
    pathlib.Path(path).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "flag_on", "lines", "kills", "baseline rows")}, indent=1,
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
