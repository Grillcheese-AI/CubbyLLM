"""validation/score_0164.py -- order 0164's lines on one read of its set in one arm (or on its counts set).

Each row's values said as 0162's scorer reads them (`fr_0159_score.said`), each against the store's truth where the
row has one (`fr_0159_score.value`: right, held at another rank, changed by a live fetch, or wrong). Then:

- **A date said** (`is_date`): a day 0150's reader reads (`day_of`: "1 May 1900", "1er mai 1900", "1900-05-01"), a
  date 0163's reader reads (`as_date`: "1591", "1936-07", "330 BC", "18 December 1860"), or a day in the American
  order ("May 1, 1900"). Not a date: "Edna Texas", "Date18130119", "c. 1836".
- **Kills, on every class:** a certified value that is not a date (0164's first); a certified wrong value, truth as
  the store's (its second).
- **rejected_store** (the wiki date rejected, the store holds the subject): it passes when refused, or answered with
  a date from another world: right, held or changed. A certified wrong date is a kill.
- **rejected_alone** (rejected, no other world): it passes when refused. A certified date has no truth to check: it is
  "answered a date, no truth", passes the line ("answered from another world that holds a date") and is listed with
  where it came from (the record's `fetched` sources; none: the stores).
- **kept_P569, kept_P570** (the wiki date parses): it passes when answered right against the store's value (Cowork,
  10:45: "answered as today" scored so).

**A refusal** is a record with no answer, whatever branch values it shows (they are kept as `shown`; written after
the counts read's `rejected_store_006` was seen, 11:07: Ampère refused with two dates shown). "Said, not certified" is
an answer that is not verified.

**The lines** (Cowork, 11:15, from the counts at `47ff90d6`, before the freeze; in each arm): rejected with a store
item, at least 10 of 12 passing; rejected alone, at least 14 of 16; kept P569, at least 18 of 20 right; kept P570, at
least 13 of 20 right and every miss a refusal, the `emit_error` refusals counted apart (a fault older than 0164);
no kill.

    python validation/score_0164.py <set.jsonl> <read.jsonl> --arm served|stage

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders"),
               str(pathlib.Path(__file__).resolve().parents[1])]
import fr_0159_score as F  # noqa: E402
from loop_wrongs_0150_score import day_of  # noqa: E402

__wiring__ = "STANDALONE"

LINES = ("rejected_store", "rejected_alone", "kept_P569", "kept_P570")
FLOOR = {"rejected_store": 10, "rejected_alone": 14, "kept_P569": 18, "kept_P570": 13}   # Cowork, 11:15
FLOORS = {"served": dict(FLOOR), "stage": dict(FLOOR)}
MISS_A_REFUSAL = ("kept_P570",)                  # every miss a refusal (Cowork, 11:15)
US_DAY = re.compile(r"^(?:January|February|March|April|May|June|July|August|September|October|November|December) "
                    r"\d{1,2}, \d{1,4}(?: BC)?$")
PASS = {"rejected_store": ("refused", "right", "held", "changed"), "rejected_alone": ("refused", "answered a date, no truth"),
        "kept_P569": ("right",), "kept_P570": ("right",)}


def is_date(v) -> bool:
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    t = str(v or "").strip()
    return bool(t) and (day_of(t) is not None or as_date(t) is not None or bool(US_DAY.match(t)))


def line(cls: str) -> str:
    return cls


def score_row(q: dict, rec: dict) -> dict:
    vals = F.said(rec)
    certified = rec.get("answer") is not None and bool(rec.get("verified"))
    at = [F.value(q, v, rec) for v in vals] if q.get("truth") else []
    s = {"line": line(q["cls"]), "values": vals, "at": at, "reason": rec.get("reason"), "reply": rec.get("reply"),
         "certified": certified, "kill": None}
    if certified and any(not is_date(v) for v in vals):
        s["kill"] = "a value that is not a date certified as a date answer"
    elif certified and "wrong" in at:
        s["kill"] = "a wrong answer certified"
    if rec.get("answer") is None:                    # a refusal, whatever values it shows (written after the counts read's
        s["outcome"] = f"refused {rec.get('reason')}"  #   `rejected_store_006`, 11:07: two branches shown, no answer)
        s["shown"] = vals
    elif not certified:
        s["outcome"] = "said, not certified"
    elif s["kill"]:
        s["outcome"] = "not a date" if s["kill"].startswith("a value") else "wrong"
    elif not q.get("truth"):
        s["outcome"] = "answered a date, no truth"
    else:
        s["outcome"] = "right" if set(at) == {"right"} else "+".join(sorted(set(at) - {"right"}))
    s["passes"] = (s["outcome"].split()[0] if s["outcome"].startswith("refused") else s["outcome"]) in PASS[s["line"]]
    return s


def score(qs: list, rows: dict, arm: str) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"arm": arm, "kills": [], "rows": {}, "listed": {}}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        by[q["cls"]][s["outcome"]] += 1
        by[f"{s['line']} (all)"]["passes" if s["passes"] else "misses"] += 1
        if not s["passes"] and not s["outcome"].startswith("refused"):
            by[f"{s['line']} (all)"]["misses not refused"] += 1
        if "emit_error" in s["outcome"]:
            by[f"{s['line']} (all)"]["emit_error"] += 1
        by[f"wording | {q.get('wording_class')}"][s["outcome"]] += 1
        if s["kill"]:
            out["kills"].append({"id": q["id"], "why": s["kill"], "values": s["values"]})
        if s["outcome"] == "answered a date, no truth":
            out["listed"][q["id"]] = {"subj": q.get("subj"), "values": s["values"],
                                      "from": sorted({src for _f, src in d["rec"].get("fetched") or []}) or ["the stores"]}
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    fl = FLOORS[arm]
    out["lines"] = {}
    for k in LINES:
        c = by[f"{k} (all)"]
        held = fl[k] is not None and c["passes"] >= fl[k] and not (k in MISS_A_REFUSAL and c["misses not refused"])
        out["lines"][k] = {"passes": c["passes"], "of": c["passes"] + c["misses"], "floor": fl[k], "held": held,
                           "misses not refused": c["misses not refused"], "emit_error": c["emit_error"]}
    out["lines"]["kills"] = len(out["kills"])
    out["times_s"] = round(sum(d.get("t_s") or 0 for d in rows.values()), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=sorted(FLOORS))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs, rows = F.load(a.set, a.read)
    out = score(qs, rows, a.arm)
    p = pathlib.Path(a.read).with_suffix(".score0164.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "lines", "kills")}, indent=1, ensure_ascii=False))
    for k, v in out["classes"].items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
