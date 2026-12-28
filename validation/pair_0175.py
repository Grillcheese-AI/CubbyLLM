"""validation/pair_0175.py -- order 0175's third kill: **two reads of one set at one commit on one snapshot that
differ, one row**, with Cowork's rule on live misses (2026-12-28 06:09, set before the pair was read):

- a row differs when its record (`regression_0166.RECORD`) or the words the board shows (`lang_0166.board_said`) do;
- a differing row is **the network**, not a kill, only when both reads fetched one request live for it
  (``pin_fetched``: the request's id, the same in both reads of one snapshot) and the bodies differ by hash; both
  hashes are reported;
- any other differing row is a kill.

    python validation/pair_0175.py <read a.jsonl> <read b.jsonl> --out <json>

Wired: STANDALONE (validation; reads two reads, writes one JSON).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import lang_0166 as L  # noqa: E402
import regression_0166 as G  # noqa: E402

__wiring__ = "STANDALONE"


def network(ra: dict, rb: dict) -> list[dict]:
    """The requests both reads fetched live for the row, whose bodies differ by hash."""
    a = {rid: h for rid, h in ra.get("pin_fetched") or ()}
    b = {rid: h for rid, h in rb.get("pin_fetched") or ()}
    return [{"request": rid, "a": a[rid], "b": b[rid]} for rid in sorted(set(a) & set(b)) if a[rid] != b[rid]]


def pair(a: str, b: str) -> dict:
    rows_b = {r["id"]: r for r in G._rows(b)}
    out = {"rows": 0, "the same": 0, "differ": 0, "network": [], "kill rows": [], "unmatched": 0}
    for ra in G._rows(a):
        rb = rows_b.get(ra["id"])
        if rb is None or rb.get("text") != ra.get("text"):
            out["unmatched"] += 1
            continue
        out["rows"] += 1
        na, nb = ra.get("rec") or {}, rb.get("rec") or {}
        if all(na.get(k) == nb.get(k) for k in G.RECORD) and L.board_said(na)[0] == L.board_said(nb)[0]:
            out["the same"] += 1
            continue
        out["differ"] += 1
        net = network(ra, rb)
        row = {"id": ra["id"], "said a": L.board_said(na)[0], "said b": L.board_said(nb)[0]}
        if net:
            out["network"].append({**row, "fetches": net})
        else:
            out["kill rows"].append(row)
    out["kill"] = bool(out["kill rows"]) or bool(out["unmatched"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--out", required=True)
    x = ap.parse_args(argv)
    got = pair(x.a, x.b)
    pathlib.Path(x.out).write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in got.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
