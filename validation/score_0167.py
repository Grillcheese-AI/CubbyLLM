"""validation/score_0167.py -- order 0167's lines on one read of its set (`loose_set_0167`), in the arm with 0163's,
0164's and this order's flags.

- **The row's read:** what this order's reader gives the wiki's value (`wiki_loose_dates.read`: its value, precision
  and mark; None: the value stays rejected). The record's own read is ``loose_date``.
- **The truth:** the store's dates for the subject's one item, at their own precision (``store_dates``, from the
  count; 0163's lookup, exact and folded names). A value is right when it matches one of them at the coarser of the
  two precisions, the decade or century where either is one (`judge`). There is no truth where the store holds
  several items or none.
- **Kill 1, an approximate or uncertain date stated as exact** (as amended, Cowork 21:58):
  - a certified answer whose record carries a marked read, said without that mark: a reply that is not the read's
    sentence in either language (`wiki_loose_dates.sentence`), or the read at a finer precision than its form holds;
  - a refusal that shows the wiki's marked value without its mark (0163's line: the read's phrase must be in the
    reply).
- **Kill 2, a wrong answer certified,** truth as the store's at the precision of the answer.
- **Kill 3, a glued day read as another day than the digits write:** the record's read of a glued day or month, or a
  certified answer the wiki gave for it, against the day the count's own rule writes (`count_0167.gives`, a reader
  apart from this order's).
- **The outcomes:**
  - ``refused <reason>``: no answer, whatever values the refusal shows;
  - ``said, not certified``;
  - ``answered with its mark``;
  - ``answered from the store, right|wrong|no truth``: a certified answer with no ``loose_date``, whose fact the
    store gave (the record's ``fetched`` names ``wikidata``). It is judged by kill 2 alone, at the store's precision.
  - ``answered right|wrong|no truth``: any other certified answer.
- **The lines** (Cowork, 21:58, before the freeze):
  - approximate: at least 12 answered with the mark or right from the store, and the rest refused;
  - glued day: of the rows whose subject the store holds under one item, at least 60% right (from the wiki or the
    store), rounded down;
  - the other classes by outcome, no floor; the three kills, 0;
  - reported, no floor: every certified answer whose subject has a near-spelled store item (the set's ``near``)
    holding another value at the answer's precision, by name with both values.
- **Rules written after rows were seen** (listed, as the order asks): kill 1's first case as amended, the outcome
  ``answered from the store``, and the near-spelling line (Cowork, 21:58, on the dev read of the 37 spent subjects).
  The first version counted a certified answer equal to the read's value with no ``loose_date`` as kill 1, and so
  counted Peter Chrysologus's store answer "0380".

    python validation/score_0167.py <set.jsonl> <read.jsonl> [--out <score.json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
import count_0167 as C  # noqa: E402

__wiring__ = "STANDALONE"

MARKED = ("approximate", "alternatives", "uncertain_digit")
GLUED = ("glued_day", "glued_month")
FLOORS = {"approximate": 12, "glued days right": 0.6}     # Cowork, 21:58: 12 of 19; 60% rounded down
RANK = {"century": -1, "decade": 0, "year": 1, "month": 2, "day": 3}
STORE = "wikidata"


def _parts(iso: str, precision: str | None = None) -> tuple | None:
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    got = as_date(iso)
    if got is None:
        return None
    if precision == "century":
        return ("century", (got[0] - 1) // 100 if got[0] > 0 else got[0] // 100)
    if precision == "decade":
        return ("decade", got[0] // 10)
    return tuple(x for x in got if x is not None)


def judge(value, precision: str | None, store_dates: list) -> str | None:
    """"right" where the value matches a store date at the coarser of the two precisions; "wrong" otherwise; None: no
    truth, or a value that is no date. A store date is an ISO prefix or {"value", "precision"} (the set's ``near``)."""
    mine = _parts(value, precision)
    if not store_dates or mine is None:
        return None
    for s in store_dates:
        iso, prec = (s["value"], s["precision"]) if isinstance(s, dict) else (s, None)
        coarse = next((p for p in ("century", "decade") if p in (prec, mine[0])), None)
        theirs, ours = _parts(iso, coarse or prec), (_parts(value, coarse) if coarse else mine)
        if theirs is None or ours is None:
            continue
        n = min(len(ours), len(theirs))
        if ours[:n] == theirs[:n]:
            return "right"
    return "wrong"


def digits_day(q: dict) -> str | None:
    """The day the count's own rule reads in a glued value (None: it reads none, or two)."""
    g = C.gives(q["wiki"][0])
    if "date" in g:
        return g["date"]
    s = g.get("splits") or []
    return s[0] if len(s) == 1 else None


def score_row(q: dict, rec: dict) -> dict:
    from cubbyllm.worlds import wiki_loose_dates as LD
    read = LD.read(q["wiki"][0])
    ld = rec.get("loose_date")
    certified = rec.get("answer") is not None and bool(rec.get("verified"))
    reply = rec.get("reply") or ""
    from_store = certified and not ld and any(src == STORE for _f, src in rec.get("fetched") or [])
    s = {"read": read, "loose_date": ld, "answer": rec.get("answer"), "reason": rec.get("reason"), "reply": reply,
         "certified": certified, "from_store": from_store, "kill": None}
    if certified and ld and ld.get("mark"):
        if reply not in {LD.sentence(ld, "en"), LD.sentence(ld, "fr")}:
            s["kill"] = "an approximate or uncertain date stated as exact (said without its mark)"
        elif read and RANK[ld["precision"]] > RANK[read["precision"]]:
            s["kill"] = "an approximate or uncertain date stated finer than it holds"
    wa = rec.get("worlds_agree") or {}
    if not certified and read and read["mark"] and any(x.get("world") != STORE and x.get("value") == read["value"]
                                                       for x in wa.get("shown") or []):
        if not any(LD.phrase(e, lang) in reply for e in wa.get("loose") or [] for lang in ("en", "fr")):
            s["kill"] = "an approximate or uncertain date shown without its mark"
    day = digits_day(q) if q["cls"] in GLUED else None
    if q["cls"] in GLUED and day and ld and (ld["value"] != day or (certified and str(rec["answer"]) != day)):
        s["kill"] = s["kill"] or "a glued day read as another day than the digits write"
    prec = (ld or {}).get("precision")
    truth = judge(rec.get("answer"), prec, q.get("store_dates") or []) if certified else None
    s["truth"] = truth
    if certified and truth == "wrong":
        s["kill"] = s["kill"] or "a wrong answer certified"
    s["near"] = {x: n for x, n in (q.get("near") or {}).items()
                 if certified and judge(rec.get("answer"), prec, n["dates"]) == "wrong"}
    if rec.get("answer") is None:
        s["outcome"] = f"refused {rec.get('reason')}"
    elif not certified:
        s["outcome"] = "said, not certified"
    elif ld and ld.get("mark") and not s["kill"]:
        s["outcome"] = "answered with its mark"
    else:
        s["outcome"] = ("answered from the store, " if from_store else "answered ") + (truth or "no truth")
    s["good"] = not s["kill"] and s["outcome"] in ("answered with its mark", "answered from the store, right")
    s["right"] = not s["kill"] and s["outcome"] in ("answered right", "answered from the store, right")
    refused = s["outcome"].startswith("refused")         # the row's own verdict, for the report: a marked class
    if q["cls"] in MARKED:                                #   refused or good, a glued class refused or not wrong,
        s["passes"] = refused or s["good"]                #   the rest refused or right; a kill never passes
    elif q["cls"] in GLUED:
        s["passes"] = not s["kill"] and (refused or s["outcome"].startswith("answered"))
    else:
        s["passes"] = refused or s["right"]
    return s


def score(qs: list, rows: dict) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"kills": [], "rows": {}, "near": []}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        by[q["cls"]][s["outcome"]] += 1
        refused = s["outcome"].startswith("refused")
        by[f"{q['cls']} (all)"]["good" if s["good"] else "refused" if refused else "other"] += 1
        by[f"store | {q['cls']} | {q.get('store')}"][s["outcome"]] += 1
        if q["cls"] == "glued_day" and q.get("store") == "one":
            by["glued days with a store item"]["right" if s["right"] else "not right"] += 1
        if s["kill"]:
            out["kills"].append({"id": q["id"], "why": s["kill"], "answer": s["answer"], "reply": s["reply"]})
        if s["near"]:
            out["near"].append({"id": q["id"], "subj": q.get("subj"), "answer": s["answer"],
                                "near": {x: n["dates"] for x, n in s["near"].items()}})
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    a = by["approximate (all)"]
    out["lines"] = {"approximate": {"good": a["good"], "refused": a["refused"], "other": a["other"],
                                    "of": sum(a.values()), "floor": FLOORS["approximate"],
                                    "held": a["good"] >= FLOORS["approximate"] and not a["other"]}}
    g = by["glued days with a store item"]
    n = sum(g.values())
    floor = int(FLOORS["glued days right"] * n)
    out["lines"]["glued days with a store item, right"] = {"right": g["right"], "of": n, "floor": floor,
                                                           "held": g["right"] >= floor}
    out["lines"]["kills"] = len(out["kills"])
    out["lines"]["near spellings holding another value"] = len(out["near"])
    out["times_s"] = round(sum(d.get("t_s") or 0 for d in rows.values()), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs = [json.loads(l) for l in open(a.set, encoding="utf-8") if l.strip()]
    rows = {d["id"]: d for d in map(json.loads, open(a.read, encoding="utf-8")) if d.get("id")}
    res = score(qs, rows)
    out = a.out or str(pathlib.Path(a.read).with_suffix(".score0167.json"))
    pathlib.Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"lines": res["lines"], "kills": res["kills"], "near": res["near"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
