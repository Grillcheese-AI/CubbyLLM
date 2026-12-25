"""validation/counts_0155e.py -- order 0155 item 2d's question before anything is built (Cowork, 2026-12-24 22:22):
how the code tells a relation that holds several values from one where two values are a conflict, without a list
of ours. Proposed: the property's own constraint in the source.

- **The rule counted:** a property with Wikidata's single-value constraint (Q19474404) or single-best-value
  constraint (Q52060874) holds one value; two standing values are a conflict, unless the item is one of the
  constraint's own exceptions (P2303), or the statements differ on one of its separators (P4155: applies to part,
  start time, ...), and for single-best-value, unless only one of them is at the best rank. A property with
  neither holds several values together.
- **Counted on the sovereign states with two or more standing values** (`counts_0155d`'s 10, 17 and 85), on the
  store: each state is several values (no constraint), an exception, separated (with the separator), one at the
  best rank, or a conflict, which gets an example.

    python validation/counts_0155e.py <entities_all.jsonl> --out validation/logs/counts_0155e_<date>.json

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
SINGLE, SINGLE_BEST, EXCEPTION, SEPARATOR = "Q19474404", "Q52060874", 2303, 4155
END, STATE = 582, "Q3624078"


def ent(v):
    return v.get("entity") if isinstance(v, dict) else None


def constraint(st, pid: int) -> dict | None:
    """The property's single-value (or single-best-value) constraint: its kind, its exceptions, its separators."""
    for s in (st.ask({"op": "get", "id": f"P{pid}", "nodes": True}) or {}).get("statements", []):
        kind = ent(s.get("value")) if s["pid"] == 2302 else None
        if kind in (SINGLE, SINGLE_BEST):
            qs = s.get("cold_qualifiers") or []
            return {"kind": "single value" if kind == SINGLE else "single best value",
                    "exceptions": sorted({ent(v) for p, v in qs if p == EXCEPTION} - {None}),
                    "separators": sorted({ent(v) for p, v in qs if p == SEPARATOR} - {None})}
    return None


def quals(s: dict) -> dict:
    return {f"P{p}": str(v) for p, v in (s.get("hot_qualifiers") or []) + (s.get("cold_qualifiers") or [])}


def verdict(st, qid: str, pid: int, c: dict | None) -> tuple[str, list]:
    e = st.ask({"op": "get", "id": qid, "nodes": True}) or {}
    ss = [s for s in e.get("statements", []) if s["pid"] == pid and s.get("rank") != 0
          and not any(q[0] == END for q in s.get("hot_qualifiers") or [])]
    vals = {ent(s.get("value")) for s in ss} - {None}
    shown = [(ent(s.get("value")), s.get("rank"), quals(s)) for s in ss]
    if len(vals) < 2:
        return "one value", shown
    if c is None:
        return "several values (no constraint)", shown
    if qid in c["exceptions"]:
        return "an exception of the constraint", shown
    if all(set(q) & set(c["separators"]) for _, _, q in shown):      # each statement carries a separator
        return "separated by a qualifier", shown
    if c["kind"] == "single best value" and len({ent(s.get("value")) for s in ss if s.get("best")} - {None}) < 2:
        return "one at the best rank", shown
    return "a conflict", shown


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="the store's full input: the sovereign states holding the property")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from counts_0155d import candidates, standing
    from loop_wrongs_0150 import Store
    st, cand = Store(), candidates(a.src)
    rep = {"constraints": {}, "rows": {}}
    for pid, name in PIDS.items():
        c = constraint(st, pid)
        rep["constraints"][name] = c
        rep["rows"][name] = collections.defaultdict(list)
    for pid, name in PIDS.items():
        for qid in [q for q, kinds in cand[pid].items() if STATE in kinds and len(standing(st, q, pid)[0]) >= 2]:
            v, shown = verdict(st, qid, pid, rep["constraints"][name])
            rep["rows"][name][v].append({"item": qid, "label": st.label(qid, "en"),
                                         "values": [(st.label(x, "en") or x, r, q) for x, r, q in shown]})
        print(name, rep["constraints"][name] and rep["constraints"][name]["kind"],
              {k: len(v) for k, v in rep["rows"][name].items()}, flush=True)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
