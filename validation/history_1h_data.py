"""validation/history_1h_data.py -- order 0134, step 1h: the loaders. Each record is read as its file codes it, and
no model reads a note, a name or a page. The files stay off the repo, under ``$CUBBY_WORLDS``.

- ``polities()``: Seshat Polaris-2026's Polities sheet, giving each polity's region and years.
- ``crises()``: Polaris's own CrisisDB sheet, the effect (Cowork, 2026-12-23, 05:00). A crisis is *present* when
  `decline` or `collapse` is P or IP, and *absent* when both are A. Otherwise (SU, an empty cell, any other code)
  it is *unknown* and left out. ``strict=True`` counts P alone as present: the read reported beside the line.
- ``wars()``: Brecke's Conflict Catalog (1400 on, Region 1-12) and his European extension (900-1399). The extension
  has no region; Brecke's notes say it extends regions 3 and 4, so its rows carry region "3|4".
- ``climate()``: PAGES 2k's 2013 regional temperature reconstructions (Database S2, Tab 2), {region: {year: °C}}.
  For North America the tree-ring series is read (10-year steps; pollen's are 30).
- ``crosswalk()``: ``data/cascades/regions_1h.csv``, as Cowork checked it.
"""
from __future__ import annotations

import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

import xlsx_cells  # noqa: E402

__wiring__ = "STANDALONE"

POLARIS = "seshat/Polaris2026.xlsx"
CATALOG = "conflict_catalog/Conflict-Catalog-18-vars.xlsx"
EUROPE = "conflict_catalog/Brecke-Pre-1400-European-Conflicts.xlsx"
PAGES = "pages2k/DatabaseS2-Regional-Temperature-Reconstructions.xlsx"
CROSSWALK = ROOT / "data" / "cascades" / "regions_1h.csv"
PRESENT, ABSENT = {"P", "IP"}, {"A"}
NA_SERIES = "North America - Trees"


def root() -> pathlib.Path:
    from cubbyllm import local_paths
    v = local_paths.value("CUBBY_WORLDS")
    if not v:
        raise SystemExit("CUBBY_WORLDS is not set (paths.local.json)")
    return pathlib.Path(v)


def year(text: str) -> int | None:
    try:
        return int(float(str(text).strip()))
    except ValueError:
        return None


def number(text: str) -> float | None:
    t = str(text).replace(",", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


def polities(base: pathlib.Path) -> dict[str, dict]:
    out = {}
    for r in xlsx_cells.rows(base / POLARIS, "Polities"):
        a, b = year(r["start_year"]), year(r["end_year"])
        if r["polity_id"] and a is not None and b is not None:
            out[r["polity_id"].strip()] = {"region": r["seshat_region"].strip(), "start": a, "end": b}
    return out


def status(decline: str, collapse: str, strict: bool = False) -> str:
    present = {"P"} if strict else PRESENT
    d, c = decline.strip().upper(), collapse.strip().upper()
    if d in present or c in present:
        return "present"
    if d in ABSENT and c in ABSENT:
        return "absent"
    return "unknown"


def crises(base: pathlib.Path, strict: bool = False) -> list[dict]:
    out = []
    for r in xlsx_cells.rows(base / POLARIS, "CrisisDB - Crisis consequences"):
        out.append({"polity": r["polity_id"].strip(), "region": r["seshat_region"].strip(),
                    "onset": year(r["year_from"]), "status": status(r["decline"], r["collapse"], strict)})
    return out


def wars(base: pathlib.Path) -> list[dict]:
    out = []
    for r in xlsx_cells.rows(base / CATALOG, xlsx_cells.sheets(base / CATALOG)[0]):
        out.append({"start": year(r["StartYear"]), "region": r["Region"].strip(),
                    "deaths": number(r["TotalFatalities"]), "source": "catalog"})
    for r in xlsx_cells.rows(base / EUROPE, xlsx_cells.sheets(base / EUROPE)[0]):
        out.append({"start": year(r["StartYear"]), "region": "3|4",
                    "deaths": number(r["Fatalities"]), "source": "europe_pre1400"})
    return out


def climate(base: pathlib.Path) -> dict[str, dict[int, float]]:
    """Tab 2 holds each region as four columns side by side (year, temperature, min, max) under one name in row 1
    and "Year CE" in row 2. Cells are placed by (row, column), so a series' missing years shift nothing."""
    path = base / PAGES
    g = xlsx_cells.grid(path, xlsx_cells.sheets(path)[1])
    last = max(r for r, _ in g)
    out: dict[str, dict[int, float]] = {}
    for (r, c), v in g.items():
        if r == 1 and v.strip() == "Year CE":
            series = {}
            for k in range(2, last + 1):
                yy, tt = number(g.get((k, c), "")), number(g.get((k, c + 1), ""))
                if yy is not None and tt is not None:
                    series[int(round(yy))] = tt
            out[g.get((0, c), "").strip()] = series
    if NA_SERIES in out:
        out["North America"] = out.pop(NA_SERIES)
    return {k: v for k, v in out.items() if not k.startswith("North America -")}


def crosswalk(path: pathlib.Path = CROSSWALK) -> dict[str, dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return {r["seshat_region"]: {"brecke": r["brecke_region"], "pages": r["pages2k_region"]}
                for r in csv.DictReader(f)}


def certain(cell: str) -> str | None:
    """A crosswalk cell's single region, or None when it is empty or ambiguous ("3|4")."""
    return cell if cell and "|" not in cell else None
