"""validation/builders/year_facts_1i.py -- order 0134, step 1i's worlds: the fact-record table, from the records 1i-1l read.

    python validation/builders/year_facts_1i.py [--out <facts.sqlite>]

Writes ``$CUBBY_WORLDS/history_1i/facts.sqlite`` (``cubbyllm.worlds.year_worlds``'s schema); an older table is moved
aside to ``_discard/`` first, never deleted. Every value is the file's own (no model writes one); each record names
its dataset with the reference text the file itself prints, its licence, the file and the file's sha256.

| layer | kind | source | place | rights |
|---|---|---|---|---|
| climate | temperature_anomaly (annual, C vs 1961-1990) | PAGES 2k, tab 2 | 7 regions | served |
| weather | temperature_anomaly (JJA, C vs 1961-1990) | Dobrovolny et al. 2010, "15-summer (JJA)" SPLICED | Central Europe | served |
| weather | temperature_index (annual, no unit) | REACHES (Wang and Lin 2023) | North, Central, South China | served |
| harvest | grape_harvest_date (days after 31 August) | Daux et al. 2012 | 27 regions, the file's names | served |
| volcanism | sulphur_injection (Tg S, every eruption) | eVolv2k v3 | world (|lat| <= 30) or its hemisphere | served |
| drought | drought_index (summer scPDSI, mean over the place's cells) | OWDA / NADA v2 | 1i's 30 places | served |
| prices | price_<grain> (yearly median of Standardized Value) | Allen-Unger (Clark, Mitchell rows out) | markets | served |
| war | war_onset (total deaths) | Brecke's Conflict Catalog | its regions | internal |

Wired: STANDALONE (a data builder).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import pathlib
import shutil
import statistics
import sys
import zipfile
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import history_1h_data as D  # noqa: E402
import history_1i_manifest as M  # noqa: E402
import history_1i_older as O  # noqa: E402
import history_1k_records as K  # noqa: E402
from cubbyllm.local_paths import expand  # noqa: E402
from cubbyllm.worlds.year_worlds import TABLE, Fact, add_place, create, insert  # noqa: E402

__wiring__ = "STANDALONE"

NOAA = "NOAA WDS Paleoclimatology: free of charge, cite the original reference (no licence stated)"
SOUTH = {"Antarctica", "Australasia", "South America"}
NOW = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
_sha: dict[pathlib.Path, str] = {}


def sha(p: pathlib.Path) -> str:
    if p not in _sha:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        _sha[p] = h.hexdigest()
    return _sha[p]


def reference(p: pathlib.Path, marker: str) -> str:
    """The reference block a file prints after ``marker``, up to its first blank line, as one line."""
    raw = p.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    lines = text.split("\n")
    i = next((k for k, x in enumerate(lines) if marker in x), None)
    if i is None:
        return ""
    out = [lines[i].split(marker, 1)[1].strip()]
    for x in lines[i + 1:]:
        if not x.strip() or x.startswith("#-"):
            break
        out.append(x.strip(" #\t"))
    return " ".join(w for w in out if w)


def series(facts, place, vals: dict, *, layer, kind, season, unit, source, licence, rights, path):
    for y, v in sorted(vals.items()):
        facts.append(Fact(place, y, y, "year", layer, kind, season, float(v), unit, source, licence, rights,
                          path.name, sha(path), NOW))


def build(base: pathlib.Path) -> tuple[list[Fact], list[tuple]]:
    facts: list[Fact] = []
    places: list[tuple] = [("World", None, None, ["the world", "le monde"]),
                           ("Northern Hemisphere", None, None, ["hémisphère nord"]),
                           ("Southern Hemisphere", None, None, ["hémisphère sud"])]
    p = base / D.PAGES
    for region, vals in D.climate(base).items():
        places.append((region, None, "Southern Hemisphere" if region in SOUTH else "Northern Hemisphere", []))
        series(facts, region, vals, layer="climate", kind="temperature_anomaly", season="annual",
               unit="°C, anomaly from the 1961-1990 average", path=p, licence=NOAA, rights="served",
               source="PAGES 2k Consortium (2013), regional temperature reconstructions, Database S2, tab 2")
    p = base / K.DOBROVOLNY
    places.append(("Central Europe", "Europe", None, ["Europe centrale"]))
    series(facts, "Central Europe", K.dobrovolny(base), layer="weather", kind="temperature_anomaly", season="JJA",
           unit="°C, anomaly from the 1961-1990 average", path=p, licence=NOAA, rights="served",
           source="Central European 500 Year Temperature Reconstructions, summer (JJA), spliced; "
                  + reference(p, "ORIGINAL REFERENCE:"))
    p = base / K.REACHES
    for reg, name in (("B", "North China"), ("C", "Central China"), ("D", "South China")):
        places.append((name, "Asia", None, [{"B": "Chine du Nord", "C": "Chine centrale", "D": "Chine du Sud"}[reg]]))
        series(facts, name, K.reaches(base)[f"REACHES {reg}"], layer="weather", kind="temperature_index",
               season="annual", unit="index (no unit)", path=p, licence=NOAA, rights="served",
               source=f"REACHES Reconstructed Temperature Index of China 1368-1911, region {reg}; Wang, P.-K.; "
                      "Lin, K.E. (2023), doi:10.25921/nqcg-7e62")
    p = base / K.GHD
    for name, vals in K.ghd(base).items():
        place = name.replace("GHD ", "") + " (grape harvests)"
        places.append((place, "Europe", None, []))
        series(facts, place, vals, layer="harvest", kind="grape_harvest_date", season="annual",
               unit="days after 31 August", path=p, licence=NOAA, rights="served",
               source=f"Grape harvest dates, {name[4:]}; " + reference(p, "ORIGINAL REFERENCE:"))
    p = base / M.EVOLV
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            lat, y = float(r["lat"]), int(float(r["yearCE"]))
            where = "World" if abs(lat) <= 30 else ("Northern Hemisphere" if lat > 0 else "Southern Hemisphere")
            facts.append(Fact(where, y, y, "year", "volcanism", "sulphur_injection", "event", float(r["vssi"]),
                              "Tg S", f"eVolv2k v3 (Toohey and Sigl), eruption at latitude {lat:g}", "CC BY 4.0",
                              "served", p.name, sha(p), NOW))
    atlas = {b["place"]: b["atlas"] for b in O.boxes()}
    for place, vals in O.drought(base).items():
        a = atlas.get(place, "owda")
        p = base / (O.OWDA_TXT if a == "owda" else O.NADA)
        places.append((place, "Europe" if a == "owda" else "North America", None, []))
        src = ("Old World Drought Atlas (Cook et al. 2015)" if a == "owda" else
               "North American Drought Atlas v2; " + reference(base / "older_1i/nada/readme-NADAv2-2008.txt",
                                                               "SUGGESTED DATA CITATION:"))
        series(facts, place, vals, layer="drought", kind="drought_index", season="JJA", unit="scPDSI", path=p,
               licence=NOAA, rights="served", source=src + "; the mean over the place's cells")
    markets = K.markets()
    for m, row in markets.items():
        places.append((m, row.get("drought_place") or None, None, []))
    facts += prices(base, set(markets))
    p = base / D.CATALOG
    for w in D.wars(base):
        if w["start"] is not None and w["deaths"] is not None:
            src_p = p if w["source"] == "catalog" else base / D.EUROPE
            facts.append(Fact(f"Brecke region {w['region']}", w["start"], w["start"], "year", "war", "war_onset",
                              "event", w["deaths"], "deaths", "Brecke, Conflict Catalog" +
                              (" (Europe 900-1399)" if w["source"] != "catalog" else ""),
                              "no licence stated", "internal", src_p.name, sha(src_p), NOW))
    return facts, places


def prices(base: pathlib.Path, markets: set[str]) -> list[Fact]:
    p = base / K.ALLEN_UNGER
    z = zipfile.ZipFile(p)
    vals: dict[tuple, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    units: dict[tuple, set] = defaultdict(set)
    for name in z.namelist():
        stem = name[:-4] if name.endswith(".csv") else ""
        if not stem or stem.rsplit("_", 1)[-1] not in K.GRAINS or stem.rsplit("_", 1)[0] not in markets:
            continue
        market, grain = stem.rsplit("_", 1)
        for r in csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8", errors="replace")):
            y, v = K._num((r.get("Year") or "").strip()), K._num((r.get("Standardized Value") or "").strip())
            if K.NOT_NEW.search(r.get("Sources") or "") or y is None or v is None or not float(y).is_integer():
                continue
            vals[(market, grain)][int(y)].append(v)
            units[(market, grain)].add(f"{r.get('Standard Currency', '').strip()} per "
                                       f"{r.get('Standard Measure', '').strip()}")
    out = []
    for (market, grain), by in vals.items():
        if len(units[(market, grain)]) != 1:
            continue  # two units in one series: not one quantity
        for y, v in sorted(by.items()):
            out.append(Fact(market, y, y, "year", "prices", f"price_{grain}", "annual", statistics.median(v),
                            next(iter(units[(market, grain)])), f"Allen-Unger Global Commodity Prices, {market} "
                            f"{grain} (yearly median of Standardized Value), doi:10.34894/IPVXMW", "CC BY-SA 4.0",
                            "served", p.name, sha(p), NOW))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=expand(TABLE))
    out = pathlib.Path(ap.parse_args().out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        aside = out.parent / "_discard"
        aside.mkdir(exist_ok=True)
        shutil.move(str(out), str(aside / f"{out.stem}_{dt.datetime.now():%Y%m%d_%H%M%S}{out.suffix}"))
    facts, places = build(D.root())
    con = create(str(out))
    seen = set()
    for pl in places:
        if pl[0] not in seen:
            seen.add(pl[0])
            add_place(con, *pl)
    insert(con, facts)
    con.commit()
    by = defaultdict(int)
    for f in facts:
        by[(f.layer, f.rights)] += 1
    print(len(facts), "facts,", len(seen), "places ->", out)
    for k, n in sorted(by.items()):
        print(" ", k, n)


if __name__ == "__main__":
    main()
