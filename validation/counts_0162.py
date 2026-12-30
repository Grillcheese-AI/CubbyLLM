"""validation/counts_0162.py -- order 0162's counts (item 5), on spent material: 0160's 375 read again in each arm
with ``CB_FIRST_ASK=1`` (`bench_0162 --dev`), set beside 0160's acceptance read of the same arm, row by row, both
scored by `score_0162` (Cowork's ruling on a refusal's shown branches applied to both).

Per arm: each class's outcomes in each read; the rows whose outcome changed, each with both turns' reason, plan,
seed, fetched entities and translations (the cause); right answers lost; new wrongs (certified) and the kill class;
the first 60 rows (0160's date-of-birth block, read first on the fresh store); and 0160's `unknown slot $N1` rows.

    python validation/counts_0162.py --set <0160's set> --arm served --base <acc0160 read> --new <cnt0162 read> [--arm ...]
        --out validation/logs/counts_0162_<date>.json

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
import score_0162 as S  # noqa: E402

__wiring__ = "STANDALONE"

KEEP = ("reason", "plan", "seed", "entities", "aliased", "answer", "verified", "restated")


def why(rec: dict) -> dict:
    return {k: rec.get(k) for k in KEEP if rec.get(k) not in (None, [], "")}


def compare(qs: list, base: dict, new: dict, names, arm: str) -> dict:
    a, b = S.score(qs, base, names, arm), S.score(qs, new, names, arm)
    changed, gained = [], 0
    for q in qs:
        i = q["id"]
        if i not in a["rows"] or i not in b["rows"]:
            continue
        x, y = a["rows"][i]["outcome"], b["rows"][i]["outcome"]
        if x == y and str(base[i]["rec"].get("reason")) == str(new[i]["rec"].get("reason")):
            continue
        row = {"id": i, "cls": q["cls"], "text": q["text"], "0160": x, "0162": y,
               "0160 turn": why(base[i]["rec"]), "0162 turn": why(new[i]["rec"])}
        changed.append(row)
        gained += y == "right" and x != "right"
    first = [q["id"] for q in qs[:60]]
    slot = [i for i, d in base.items() if "unknown slot" in str(d["rec"].get("reason"))]
    return {
        "arm": arm, "rows": len(new),
        "classes": {c: {"0160": a["classes"].get(c), "0162": b["classes"].get(c)}
                    for c in sorted(set(a["classes"]) | set(b["classes"]))},
        "first 60": {"right 0160": sum(a["rows"][i]["outcome"] == "right" for i in first if i in a["rows"]),
                     "right 0162": sum(b["rows"][i]["outcome"] == "right" for i in first if i in b["rows"]),
                     "of": sum(i in b["rows"] for i in first)},
        "unknown slot rows of 0160": {i: {"0162": b["rows"].get(i, {}).get("outcome"),
                                          "reason": new.get(i, {}).get("rec", {}).get("reason")} for i in slot},
        "kills 0160": a["kills"], "kills 0162": b["kills"],
        "right gained": gained, "right lost": [r for r in changed if r["0160"] == "right" and r["0162"] != "right"],
        "shown, not the store's 0162": b["shown, not the store's"],
        "changed": changed,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--arm", action="append", required=True, choices=("served", "stage"))
    ap.add_argument("--base", action="append", required=True)
    ap.add_argument("--new", action="append", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from loop_wrongs_0150 import Store
    names = Store().names
    out = {}
    for arm, base, new in zip(a.arm, a.base, a.new):
        qs, rb = F.load(a.set, base)
        _, rn = F.load(a.set, new)
        out[arm] = compare(qs, rb, rn, names, arm)
        o = out[arm]
        print(arm, "first 60:", o["first 60"], "| gained", o["right gained"], "| lost", len(o["right lost"]),
              "| kills", len(o["kills 0160"]), "->", len(o["kills 0162"]), "| changed", len(o["changed"]))
        for c, v in o["classes"].items():
            print(f"  {c}: {v['0160']} -> {v['0162']}")
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
