"""validation/history_1j_splice.py -- order 0134, step 1j: Mitchell's page segments joined into longer series by the
splice rule Cowork fixed (2026-12-23, 11:35 and 11:43), before any event is read.

For one table, country and column (sub-head), the page segments are taken in order of their first year:
- two segments sharing at least 3 years with values (non-zero) in both are spliced: the later one is scaled by the
  median of earlier / later over those years; the earlier page's values stand in the overlap, the scaled later
  values follow;
- if any overlap ratio lies outside 0.9-1.1 times that median, the splice is refused (a change of unit or of
  definition, not a continuation) and the later segment starts a new series;
- fewer than 3 shared years: the segments stay split.
The events' rules (history_1i_events.fires) are ratios to a median or a mean and sd of the years before, so a
series' scale does not change its own events; the splice only lets the 10 years before reach across a page.
"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

__wiring__ = "STANDALONE"

MIN_SHARED, SPREAD = 3, 0.10


def splice_two(a: dict[int, float], b: dict[int, float]) -> tuple[str, dict[int, float] | None]:
    """("spliced", the joined series) | ("refused", None) | ("split", None)."""
    shared = [y for y in a if y in b and a[y] and b[y]]
    if len(shared) < MIN_SHARED:
        return "split", None
    ratios = [a[y] / b[y] for y in shared]
    r = statistics.median(ratios)
    if r <= 0 or any(not (1 - SPREAD) * r <= x <= (1 + SPREAD) * r for x in ratios):
        return "refused", None
    return "spliced", {**{y: r * v for y, v in b.items()}, **a}


def splice(segments: list[dict]) -> tuple[list[dict], dict[str, int]]:
    """``segments``: series records (table, country, sub, values) of one key. Returns the joined series and counts."""
    segs = sorted(segments, key=lambda s: min(int(y) for y in s["values"]))
    counts = {"spliced": 0, "refused": 0, "split": 0}
    out, cur = [], None
    for s in segs:
        vals = {int(y): float(v) for y, v in s["values"].items()}
        if cur is None:
            cur = {**s, "values": vals, "pages": 1}
            continue
        how, joined = splice_two(cur["values"], vals)
        counts[how] += 1
        if how == "spliced":
            cur = {**cur, "values": joined, "pages": cur["pages"] + 1}
        else:
            out.append(cur)
            cur = {**s, "values": vals, "pages": 1}
    if cur is not None:
        out.append(cur)
    return out, counts


def series(base: pathlib.Path, path: str) -> tuple[list[dict], dict[str, dict[str, int]]]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for line in open(base / path, encoding="utf-8"):
        s = json.loads(line)
        groups[(s["table"], s["country"], s.get("sub"))].append(s)
    out, by_table = [], defaultdict(lambda: {"segments": 0, "series": 0, "spliced": 0, "refused": 0, "split": 0})
    for (table, _, _), segs in sorted(groups.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        joined, c = splice(segs)
        out += [{**j, "values": {str(y): v for y, v in sorted(j["values"].items())}} for j in joined]
        t = by_table[table]
        t["segments"] += len(segs)
        t["series"] += len(joined)
        for k, v in c.items():
            t[k] += v
    return out, dict(by_table)
