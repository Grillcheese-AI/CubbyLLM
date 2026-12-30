"""Order 0160: one read's reported parts, beside the frozen scorer (`score_0160.py`, whose lines and kills it takes as
they are; it decides no line). Cowork's 19:14 note lists them, for each arm:

- the unseen class by wording (`report_0159.by_wording`): rows, placed on the row's item (the walk's seed is one of
  the item's names), the form matched (the plan names the row's relation), the tense read, right, refused by reason;
  and how many the placement placed a span on (`placed`, empty in the served arm, which has no placement);
- every answer that is not the store's, with its row (any value said that is not right: held, changed, wrong, or
  said on a row not judged), and the changed facts by id;
- the kills by class; the source's errors (`report_0159.network`); the times.

    python validation/report_0160.py <set.jsonl> <read.jsonl>       (after score_0160.py wrote <read>.score0160.json)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import report_0159 as R  # noqa: E402

__wiring__ = "STANDALONE"


def placed(qs: list, recs: dict) -> dict:
    out = collections.Counter()
    for q in qs:
        if q["cls"] == "unseen" and q["id"] in recs:
            out[f"{q['lang']} | {q['wording']}"] += bool((recs[q["id"]].get("placed") or {}).get("placed"))
    return dict(out)


def not_store(qs: list, recs: dict, scored: dict) -> list:
    out = []
    for q in qs:
        s = scored.get(q["id"])
        if s and s["values"] and s["outcome"] != "right":
            t = q.get("truth") or {}
            out.append({"id": q["id"], "cls": q["cls"], "text": q["text"], "said": s["values"], "outcome": s["outcome"],
                        "verified": bool(recs[q["id"]].get("verified")), "store": t.get("names", [t.get("said")])[:3]})
    return out


def changed(qs: list, scored: dict) -> list:
    """`report_0159.changed`, on rows a truth judges (a row with none carries no `at`)."""
    return R.changed([q for q in qs if "at" in scored.get(q["id"], {})], scored)


def by_wording(qs: list, recs: dict, scored: dict) -> dict:
    """`report_0159.by_wording`, with a turn whose tense is None (a noun asks none) written "None", as the scorer does."""
    tensed = {k: {**v, "tenses": [str(t) for t in v.get("tenses", [])]} for k, v in scored.items()}
    return R.by_wording(qs, recs, tensed)


def report(qs: list, lines: list, score: dict) -> dict:
    recs, scored = {d["id"]: d["rec"] for d in lines}, score["rows"]
    cls = {q["id"]: q["cls"] for q in qs}
    ts = [d["t_s"] for d in lines if isinstance(d.get("t_s"), (int, float))]
    return {"arm": score["arm"], "lines": score["lines"], "kills": score["kills"],
            "kills by class": dict(collections.Counter(cls[k["id"]] for k in score["kills"])),
            "unseen by wording": by_wording(qs, recs, scored), "unseen placed (a span)": placed(qs, recs),
            "not the store's": not_store(qs, recs, scored), "changed facts": changed(qs, scored),
            "network": R.network(lines),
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
    score = json.loads(pathlib.Path(a.read).with_suffix(".score0160.json").read_text(encoding="utf-8"))
    out = report(qs, lines, score)
    p = pathlib.Path(a.read).with_suffix(".report0160.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("lines",)}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
