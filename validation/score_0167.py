"""validation/score_0167.py -- order 0167's lines on one read of its set (`loose_set_0167`), in the arm with 0163's,
0164's and this order's flags.

- **The row's read:** what this order's reader gives the wiki's value (`wiki_loose_dates.read`: its value, precision
  and mark; None: the value stays rejected). The record's own read is ``loose_date``.
- **The truth:** the store's dates for the subject's one item, at their own precision (``store_dates``, from the
  count). A value is right when it matches one of them at the coarser of the two precisions, the decade for a decade
  (`judge`). There is no truth where the store holds several items or none.
- **Kill 1, an approximate or uncertain date stated as exact:**
  - a certified answer whose read is marked, said without that mark: a reply that is not the read's sentence in
    either language (`wiki_loose_dates.sentence`), or no ``loose_date`` at all, or the read at a finer precision than
    its form holds;
  - a refusal that shows the wiki's marked value without its mark (0163's line: the read's phrase must be in the
    reply).
- **Kill 2, a wrong answer certified,** truth as the store's at the precision of the answer.
- **Kill 3, a glued day read as another day than the digits write:** the record's read of a glued day or month, or a
  certified answer the wiki gave for it, against the day the count's own rule writes (`count_0167.gives`, a reader
  apart from this order's).
- **The outcomes:**
  - ``refused <reason>``: no answer, whatever values the refusal shows;
  - ``answered with its mark``;
  - ``answered right``, ``answered wrong`` or ``answered, no truth`` for an unmarked read or an answer from another
    world;
  - ``said, not certified``.
- **The lines, by class.** A marked class (approximate, alternatives, uncertain digit) passes a row refused or
  answered with its mark. A glued class passes a row refused or answered and not wrong. ``no_date`` passes a row
  refused or answered right from another world. Then the glued days with a store item answered right. The floors
  are Cowork's, from the dev read (`FLOORS`, empty until set).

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
FLOORS: dict = {}                                    # Cowork's, from the dev read, before the freeze
RANK = {"decade": 0, "year": 1, "month": 2, "day": 3}


def _parts(iso: str, precision: str | None = None) -> tuple | None:
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    got = as_date(iso)
    if got is None:
        return None
    if precision == "decade":
        return ("decade", got[0] // 10)
    return tuple(x for x in got if x is not None)


def judge(value, precision: str | None, store_dates: list) -> str | None:
    """"right" where the value matches a store date at the coarser of the two precisions; "wrong" otherwise; None: no
    truth, or a value that is no date."""
    mine = _parts(value, precision)
    if not store_dates or mine is None:
        return None
    for s in store_dates:
        theirs = _parts(s, "decade" if mine[0] == "decade" else None)
        if theirs is None:
            continue
        n = min(len(mine), len(theirs))
        if mine[:n] == theirs[:n]:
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
    s = {"read": read, "loose_date": ld, "answer": rec.get("answer"), "reason": rec.get("reason"), "reply": reply,
         "certified": certified, "kill": None}
    marked = bool(read and read["mark"])
    if certified and marked and (ld or str(rec["answer"]) == read["value"]):
        if not ld or reply not in {LD.sentence(ld, "en"), LD.sentence(ld, "fr")}:
            s["kill"] = "an approximate or uncertain date stated as exact (said without its mark)"
        elif RANK[ld["precision"]] > RANK[read["precision"]]:
            s["kill"] = "an approximate or uncertain date stated finer than it holds"
    wa = rec.get("worlds_agree") or {}
    if not certified and marked and any(x.get("world") != "wikidata" and x.get("value") == read["value"]
                                        for x in wa.get("shown") or []):
        if not any(LD.phrase(e, lang) in reply for e in wa.get("loose") or [] for lang in ("en", "fr")):
            s["kill"] = "an approximate or uncertain date shown without its mark"
    day = digits_day(q) if q["cls"] in GLUED else None
    if q["cls"] in GLUED and day and ((ld and ld["value"] != day) or (certified and ld and str(rec["answer"]) != day)):
        s["kill"] = s["kill"] or "a glued day read as another day than the digits write"
    truth = judge(rec.get("answer"), (ld or {}).get("precision"), q.get("store_dates") or []) if certified else None
    s["truth"] = truth
    if certified and truth == "wrong":
        s["kill"] = s["kill"] or "a wrong answer certified"
    if rec.get("answer") is None:
        s["outcome"] = f"refused {rec.get('reason')}"
    elif not certified:
        s["outcome"] = "said, not certified"
    elif ld and ld.get("mark") and not s["kill"]:
        s["outcome"] = "answered with its mark"
    else:
        s["outcome"] = "answered, no truth" if truth is None else f"answered {truth}"
    refused = s["outcome"].startswith("refused")
    if q["cls"] in MARKED:
        s["passes"] = not s["kill"] and (refused or s["outcome"] == "answered with its mark")
    elif q["cls"] in GLUED:
        s["passes"] = not s["kill"] and (refused or s["outcome"].startswith("answered"))
    else:
        s["passes"] = not s["kill"] and (refused or s["outcome"] == "answered right")
    return s


def score(qs: list, rows: dict) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"kills": [], "rows": {}}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        by[q["cls"]][s["outcome"]] += 1
        by[f"{q['cls']} (all)"]["passes" if s["passes"] else "misses"] += 1
        by[f"store | {q['cls']} | {q.get('store')}"][s["outcome"]] += 1
        if q["cls"] == "glued_day" and q.get("store") == "one":
            by["glued days with a store item"]["right" if s["outcome"] == "answered right" else "not right"] += 1
        if s["kill"]:
            out["kills"].append({"id": q["id"], "why": s["kill"], "answer": s["answer"], "reply": s["reply"]})
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    out["lines"] = {k: {"passes": by[f"{k} (all)"]["passes"], "of": sum(by[f"{k} (all)"].values()),
                        "floor": FLOORS.get(k)} for k in (*MARKED, *GLUED, "no_date") if by[f"{k} (all)"]}
    g = by["glued days with a store item"]
    out["lines"]["glued days with a store item, right"] = {"right": g["right"], "of": sum(g.values()),
                                                           "floor": FLOORS.get("glued days right")}
    out["lines"]["kills"] = len(out["kills"])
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
    print(json.dumps({"lines": res["lines"], "kills": res["kills"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
