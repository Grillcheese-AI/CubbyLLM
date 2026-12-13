"""validation/system_eval/guards_read_0136.py -- order 0136's acceptance read, from run_c's records: 0101's two served
arms on its fixed sample (the regression arm with 2026-11-10's flags, ``then``; today's flags, ``now``) rerun with
``CB_STORE_GUARDS`` off and on, and the trained arm on WebQ (webq:1746) with it on.

  off      against 0101's own records (``then_s``, ``now_s``): the verdicts, and what was said, id by id; every
           difference listed; and the whole records, their clock (``wall_s``, ``vm_s``, ``cert.at``) aside (the order: the same
           verdicts, byte for byte)
  on       against off, id by id: every changed verdict or reply listed with its cause, read from the two records:
           ``self``: the off record's last fact is a self-statement ("X is the R of X"); ``hedge``: the tier moved
           from or to "at one point"; ``faults``: the on record names ids the store failed to read; else ``other``
  counts   before (off) and after (on): self-statements spoken, the hedge said, and unmatched answers (a wrong
           answer is a spoken one the gold does not match; each new one is listed to be read by hand)
  1746     the trained arm's webq:1746, 0101's record and the rerun's with the guards on

    python validation/system_eval/guards_read_0136.py --run0101 <run_0101> --run <run_0136> [--extra <json> ...]
        [--out <json>]

Wired: STANDALONE (order 0136's read).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"
ARMS = {"then": "then_s", "now": "now_s"}
TIMING = ("wall_s", "vm_s", "times")                  # a run's clock, never the same twice


def records(folder: str) -> dict[str, dict]:
    """{bench: {id: record}} of one arm's folder."""
    out = {}
    for p in sorted(glob.glob(os.path.join(folder, "c_*_*.jsonl"))):
        bench = os.path.basename(p)[:-6].split("_", 2)[2]
        out[bench] = {r["id"]: r for r in map(json.loads, open(p, encoding="utf-8")) if r}
    return out


def self_fact(r: dict) -> bool:
    """The record's last fact says its subject is its own value."""
    from cubbyllm.reasoning.planner import normalize, parse_fact
    t = parse_fact((r.get("trace") or [""])[-1] or "")
    return t is not None and bool(t.subj) and normalize(t.subj) == normalize(t.obj)


def spoken_self(r: dict) -> bool:
    return bool(r.get("spoken")) and self_fact(r)


def cause(a: dict, b: dict) -> str:
    if self_fact(a) and not b.get("spoken") or self_fact(a) and b.get("trace") != a.get("trace"):
        return "self"
    if (a.get("tier") == "at_one_point") != (b.get("tier") == "at_one_point"):
        return "hedge"
    if b.get("store_faults"):
        return "faults"
    return "other"


def same(a: dict, b: dict) -> bool:
    return (a.get("verdict"), a.get("said")) == (b.get("verdict"), b.get("said"))


def whole(r: dict) -> str:
    """The record as written, its clock left out (``wall_s``, ``vm_s``, and the certificate's ``at``)."""
    r = {k: v for k, v in r.items() if k not in TIMING}
    if isinstance(r.get("cert"), dict):
        r["cert"] = {k: v for k, v in r["cert"].items() if k != "at"}
    return json.dumps(r, sort_keys=True, ensure_ascii=False)


def row(i: str, a: dict, b: dict, why: str | None = None) -> dict:
    out = {"id": i, "question": a.get("question"), "before": [a.get("verdict"), a.get("said"), a.get("tier")],
           "after": [b.get("verdict"), b.get("said"), b.get("tier")], "golds": a.get("golds")}
    if why:
        out["cause"] = why
    if b.get("store_faults"):
        out["store_faults"] = b["store_faults"]
    return out


def compare(before: dict, after: dict, with_cause: bool) -> dict:
    out = {}
    for bench in sorted(set(before) | set(after)):
        a, b = before.get(bench, {}), after.get(bench, {})
        ids = sorted(set(a) & set(b))
        diff = [row(i, a[i], b[i], cause(a[i], b[i]) if with_cause else None) for i in ids if not same(a[i], b[i])]
        count = lambda rs, f: sum(1 for r in rs.values() if f(r))   # noqa: E731
        out[bench] = {"ids": len(ids), "missing": sorted(set(a) ^ set(b)), "differ": len(diff), "rows": diff,
                      "records_differ": [i for i in ids if whole(a[i]) != whole(b[i])],   # beyond the clock
                      "before": {"right": count(a, lambda r: r["verdict"] == "right"),
                                 "unmatched": count(a, lambda r: r["verdict"] == "unmatched"),
                                 "self_spoken": count(a, spoken_self),
                                 "hedge": count(a, lambda r: r.get("tier") == "at_one_point")},
                      "after": {"right": count(b, lambda r: r["verdict"] == "right"),
                                "unmatched": count(b, lambda r: r["verdict"] == "unmatched"),
                                "self_spoken": count(b, spoken_self),
                                "hedge": count(b, lambda r: r.get("tier") == "at_one_point"),
                                "with_store_faults": count(b, lambda r: bool(r.get("store_faults")))},
                      "new_unmatched": [r["id"] for r in diff if r["after"][0] == "unmatched"]}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run0101", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--extra", nargs="*", default=[], help="JSON files added under their names (the labels and cold checks)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = {"order": "0136", "flag": "CB_STORE_GUARDS=1"}
    for arm, old in ARMS.items():
        ref, off, on = (records(os.path.join(d, x)) for d, x in ((a.run0101, old), (a.run, f"{arm}_off"), (a.run, f"{arm}_on")))
        out[arm] = {"off_vs_0101": compare(ref, off, False), "on_vs_off": compare(off, on, True)}
    t0, t1 = records(os.path.join(a.run0101, "trained")), records(os.path.join(a.run, "trained_on"))
    r0, r1 = t0.get("webq", {}).get("webq:1746"), t1.get("webq", {}).get("webq:1746")
    out["webq_1746"] = {"trained_0101": r0 and row("webq:1746", r0, r0)["before"], "trained_on": r1 and row("webq:1746", r1, r1)["before"]}
    out["trained_webq_on_vs_0101"] = compare({"webq": t0.get("webq", {})}, {"webq": t1.get("webq", {})}, True)
    for p in a.extra:
        out[os.path.splitext(os.path.basename(p))[0].lstrip("_")] = json.load(open(p, encoding="utf-8"))
    summary = {arm: {k: {b: {"differ": v["differ"], "records_differ": len(v["records_differ"]),
                             "new_unmatched": len(v["new_unmatched"])} for b, v in out[arm][k].items()}
                     for k in out[arm]} for arm in ARMS}
    print(json.dumps({"summary": summary, "webq_1746": out["webq_1746"]}, indent=1, ensure_ascii=False))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
            f.write("\n")


if __name__ == "__main__":
    main()
