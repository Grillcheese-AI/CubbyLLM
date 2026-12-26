"""validation/counts_0155d.py -- order 0155, Cowork's count before the ruling on two standing values (2026-12-24):
for capital (P36), currency (P38) and official language (P37), the items with two or more standing statements of
different values, offline, on the store.

- **Candidates:** the store's full input (`entities_all.jsonl`) keeps the best-rank values only (Kyrgyzstan's
  official language: Kyrgyz, not Russian), and no qualifiers. So every sovereign state holding the property is
  read on the store; the other items are read where the input holds two or more best-rank values. An item of
  another kind with one best-rank value and other standing ones is not found here.
- **Standing, on the store** (`wdstore serve`): a statement not deprecated, with no end time (P582) of its own, on
  an item with no end of its own (P576 dissolved, P582 end time) -- as 0157's id read reads the live source
  (`statement_time.read` with the item's end). Counted twice: over all the statements not deprecated (what the id
  read hands the walk), and over the best rank only (preferred where there is one).
- **By kind:** sovereign states (Q3624078), former states (Q3024240), the rest. With examples.

    python validation/counts_0155d.py <entities_all.jsonl> --out validation/logs/counts_0155d_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

__wiring__ = "STANDALONE"

PIDS = {36: "capital", 38: "currency", 37: "official language"}
END, ITEM_ENDS = 582, (576, 582)
STATE, FORMER = "Q3624078", "Q3024240"
MARKS = tuple(f"[{p}," for p in PIDS)


def candidates(path: str) -> dict:
    """{pid: {qid: kinds}}: the sovereign states holding the property, and the items with two or more values."""
    out = {p: {} for p in PIDS}
    for line in open(path, encoding="utf-8"):
        if not any(m in line for m in MARKS):
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        vals = collections.defaultdict(set)
        for pid, v in e.get("facts", []):
            if pid in PIDS:
                vals[pid].add(v)
        for pid, vs in vals.items():
            if len(vs) >= 2 or STATE in e.get("kinds", []):
                out[pid][e["id"]] = e.get("kinds", [])
    return out


def standing(st, qid: str, pid: int) -> tuple[set, set]:
    """(the values of the standing statements, of the best-rank standing ones); empty when the item has ended."""
    if any(st.truthy(qid, p) for p in ITEM_ENDS):
        return set(), set()
    ss = [s for s in st.truthy(qid, pid) if not any(q[0] == END for q in s.get("hot_qualifiers", []))]
    val = lambda s: s["value"].get("entity") if isinstance(s.get("value"), dict) else None  # noqa: E731
    return {val(s) for s in ss if val(s)}, {val(s) for s in ss if val(s) and s.get("best")}


def kind(kinds: list) -> str:
    return "sovereign state" if STATE in kinds else "former state" if FORMER in kinds else "other"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out", required=True)
    ap.add_argument("--examples", type=int, default=8)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from loop_wrongs_0150 import Store
    st, cand = Store(), candidates(a.src)
    rep = {}
    for pid, items in cand.items():
        c, ex = collections.Counter(), collections.defaultdict(list)
        for qid, kinds in items.items():
            k = kind(kinds)
            c[f"{k}: read"] += 1
            now, best = standing(st, qid, pid)
            for name, vs in (("standing", now), ("standing, best rank", best)):
                if len(vs) >= 2:
                    c[f"{k}: two or more {name}"] += 1
                    if name == "standing, best rank" and len(ex[k]) < a.examples:
                        ex[k].append({"item": qid, "label": st.label(qid, "en"),
                                      "values": sorted(filter(None, (st.label(v, "en") or v for v in vs)))})
        rep[PIDS[pid]] = {"counts": dict(sorted(c.items())), "examples": ex}
        print(PIDS[pid], json.dumps(rep[PIDS[pid]]["counts"], ensure_ascii=False), flush=True)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
