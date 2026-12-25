"""Order 0159: the read's reported parts, beside the frozen scorer (`fr_0159_score.py`, whose lines and kills it
takes as they are; it decides no line). Cowork's 11:34 note lists them:

- the unseen class by wording: rows, placed on the row's item, the form matched (the plan names the row's relation),
  the tense read, right, wrong, refused by reason;
- the dates by class; the changed facts by id (a value the live source holds and the store does not);
- the kills by class; the network (`wikidata.ERRORS` among it, as `relation_0154_score.network` sums it); the times.

    python validation/report_0159.py <set.jsonl> <read.jsonl>       (after fr_0159_score.py wrote <read>.score0159.json)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys

__wiring__ = "STANDALONE"

RELATION = {"P19": "place of birth", "P20": "place of death", "P569": "date of birth", "P570": "date of death"}
DATES = ("date_ne", "date_inv", "date_noun")


def by_wording(qs: list, recs: dict, scored: dict) -> dict:
    out = {}
    for q in qs:
        if q["cls"] != "unseen" or q["id"] not in scored:
            continue
        r, s = recs[q["id"]], scored[q["id"]]
        c = out.setdefault(f"{q['lang']} | {q['wording']}", collections.Counter())
        c["rows"] += 1
        c["placed on its item"] += s["item"] == "right"
        c["form matched"] += RELATION.get(q["pid"]) in (r.get("plan") or [])
        c[f"tense: {'+'.join(s['tenses']) or 'not read'}"] += 1
        c[s["outcome"] if s["outcome"] in ("right", "wrong") or s["outcome"].startswith("refused") else
          f"other: {s['outcome']}"] += 1
    return {k: dict(v) for k, v in out.items()}


def changed(qs: list, scored: dict) -> list:
    return [{"id": q["id"], "cls": q["cls"], "values": scored[q["id"]]["values"], "at": scored[q["id"]]["at"],
             "store": q["truth"].get("names", [])[:3]}
            for q in qs if q["id"] in scored and "changed" in scored[q["id"]]["at"]]


def network(lines: list) -> dict:
    out = collections.Counter()
    for d in lines:
        out.update({k: v for k, v in (d.get("net") or {}).items() if isinstance(v, int)})
        out["turns_retried"] += (d.get("tries") or 1) > 1
        out["network_no_answer"] += d.get("network") == "no_answer"
    return dict(out)


def report(qs: list, lines: list, score: dict) -> dict:
    recs, scored = {d["id"]: d["rec"] for d in lines}, score["rows"]
    cls = {q["id"]: q["cls"] for q in qs}
    ts = [d["t_s"] for d in lines if isinstance(d.get("t_s"), (int, float))]
    return {"unseen by wording": by_wording(qs, recs, scored),
            "dates": {c: score["classes"].get(c, {}) for c in DATES},
            "changed facts": changed(qs, scored),
            "kills by class": dict(collections.Counter(cls[k["id"]] for k in score["kills"])),
            "network": network(lines),
            "times": {"turns": len(ts), "sum_s": round(sum(ts), 1), "median_s": round(statistics.median(ts), 2)
                      if ts else None, "max_s": max(ts, default=None)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs = [json.loads(x) for x in open(a.set, encoding="utf-8")]
    lines = [json.loads(x) for x in open(a.read, encoding="utf-8")]
    score = json.loads(pathlib.Path(a.read).with_suffix(".score0159.json").read_text(encoding="utf-8"))
    out = report(qs, lines, score)
    p = pathlib.Path(a.read).with_suffix(".report0159.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
