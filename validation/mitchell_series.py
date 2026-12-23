"""validation/mitchell_series.py -- order 0134, step 1i: Mitchell's agreeing cells as yearly series.

    python validation/mitchell_series.py <cells.jsonl> <out series.jsonl> [--log <counts.json>]

- **Only cells where both readings agree** (``agree``), as proposed to Cowork, 2026-12-23.
- **A series** is (table, country, sub-head, page, unit segment, column), so it never crosses a page. Mitchell re-bases
  his price indices from page to page (137 years printed twice disagree in H1), and a page's units sit in its title,
  which the reader does not see. A page spans about 50 years, so a 10-year baseline still fits inside it.
- **Kept from each table:**
  - A6: the crude death rate (sub-head D);
  - C2: every crop;
  - C10: imports (I) and exports (E);
  - H1: every price index; a column with no sub-head is the country's index.
- **A year printed twice in one series** is kept if the values are the same, and dropped and counted if not.
- The series stay on the data root (Mitchell is internal). The log holds counts only, never values.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib

__wiring__ = "STANDALONE"

KEEP = {"A6": {"D"}, "B3": {"Involved"}, "C10": {"I", "E"}}      # C2 and H1: every sub-head


def key(c: dict) -> tuple | None:
    if not c.get("agree") or not c.get("country"):
        return None
    if not c.get("sub"):
        if c["table"] != "H1":      # H1 prints one index per country column, often with no sub-head
            return None
        c = {**c, "sub": "index"}
    if c["sub"] == "Beet":          # "Sugar Beet" read by its second word
        c = {**c, "sub": "Sugar"}
    if c["sub"] == "Invoived":      # B3's "Workers Involved" with one letter misread
        c = {**c, "sub": "Involved"}
    if c["table"] in KEEP and c["sub"] not in KEEP[c["table"]]:
        return None
    # The column's x (to 20 points) too: one country may have two indices on a page with no sub-head between them.
    return c["table"], c["country"], c["sub"], ("page", c["page"], c.get("seg", 0), round(c["x"] / 20))


def build(cells: list[dict]) -> tuple[dict, collections.Counter]:
    n = collections.Counter()
    vals = collections.defaultdict(lambda: collections.defaultdict(set))
    for c in cells:
        k = key(c)
        if k is None:
            n["left_out"] += 1
            continue
        vals[k][c["year"]].add(c["value"])
    series = {}
    for k, by in vals.items():
        s = {}
        for y, vs in by.items():
            if len(vs) == 1:
                s[y] = next(iter(vs))
            else:
                n["year_twice_differs"] += 1
        if s:
            series[k] = dict(sorted(s.items()))
    n["series"] = len(series)
    return series, n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cells")
    ap.add_argument("out")
    ap.add_argument("--log")
    a = ap.parse_args()
    cells = [json.loads(line) for line in open(a.cells, encoding="utf-8")]
    series, n = build(cells)
    with open(a.out, "w", encoding="utf-8") as f:
        for (tab, country, sub, seg), s in sorted(series.items(), key=lambda kv: str(kv[0])):
            f.write(json.dumps({"table": tab, "country": country, "sub": sub, "seg": list(seg),
                                "values": {str(y): v for y, v in s.items()}}, ensure_ascii=False) + "\n")
    counts = {"counts": dict(n), "by_table": {}}
    for tab in ("A6", "B3", "C2", "C10", "H1"):
        ss = {k: s for k, s in series.items() if k[0] == tab}
        years = [y for s in ss.values() for y in s]
        counts["by_table"][tab] = {
            "series": len(ss), "countries": len({k[1] for k in ss}), "values": len(years),
            "first_year": min(years) if years else None, "last_year": max(years) if years else None,
            "series_with_20_years": sum(1 for s in ss.values() if len(s) >= 20),
            "countries_list": sorted({k[1] for k in ss})}
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps(counts, indent=1), encoding="utf-8")
    print(json.dumps({t: {k: v for k, v in d.items() if k != "countries_list"} for t, d in
                      counts["by_table"].items()}, indent=1), json.dumps(dict(n)))


if __name__ == "__main__":
    main()
