"""validation/exp_history_0134_1h.py -- order 0134, step 1h: does a shock recorded in one dataset come before a
polity's decline or collapse, recorded in another, more often than chance? (Build 4l with Cowork's rulings of
2026-12-23, 05:00; Acceptance, step 1h.)

    python validation/exp_history_0134_1h.py [--log <path>] [--boot 1000] [--shuffles 100]

The shock kinds in the line:
- *war:* a conflict with at least 1,000 deaths starting in the polity's Brecke region;
- *cold:* a year whose PAGES 2k temperature lies more than one standard deviation below the mean of the 100 years
  before it, in the polity's PAGES 2k region.

Reported beside, never a line: Brecke's 32-death floor (every catalogued conflict), P alone as present, W = 10 and
50, and the interval over polities. *Disasters* (EM-DAT) are not read: EM-DAT begins in 1900, so the last era is
the only one it covers, and the walk-forward has no earlier era to learn its forecast from (said in the Report).

A polity joins a kind's read only through a certain crosswalk cell for that kind: an ambiguous Brecke cell drops
it from the war read, and an ambiguous or empty PAGES 2k cell from the cold read. The log, written once, holds only
counts and scores: no name of a crisis, no note.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1h_score as S  # noqa: E402

__wiring__ = "STANDALONE"

DEATHS, BASELINE, MIN_BASE = 1000, 100, 10


def cold_years(series: dict[int, float], span: int = BASELINE, min_base: int = MIN_BASE) -> set[int]:
    """Years more than 1 sd below the mean of the values in the ``span`` years before them (none after)."""
    years, out = sorted(series), set()
    for y in years:
        base = [series[k] for k in years if y - span <= k < y]
        if len(base) >= min_base and series[y] < np.mean(base) - np.std(base):
            out.add(y)
    return out


def war_years(wars: list[dict], region: str, floor: float | None) -> set[int]:
    """Start years of conflicts in ``region`` (the pre-1400 European rows, "3|4", join regions 3 and 4); with a
    floor, only rows whose deaths are given and reach it."""
    out = set()
    for w in wars:
        if w["start"] is None or not (w["region"] == region or (w["region"] == "3|4" and region in ("3", "4"))):
            continue
        if floor is None or (w["deaths"] is not None and w["deaths"] >= floor):
            out.add(w["start"])
    return out


def onsets_of(crises: list[dict]) -> dict[str, list[tuple[int, str]]]:
    out: dict[str, list] = {}
    for c in crises:
        if c["onset"] is not None:
            out.setdefault(c["polity"], []).append((c["onset"], c["status"]))
    return out


def kinds(pol, cw, wars, temps, floor=DEATHS):
    """{kind: (shocks by polity, cluster by polity, left out by reason)} for the polities with a CrisisDB row."""
    out = {"war": ({}, {}, {}), "cold": ({}, {}, {})}
    for pid, p in pol.items():
        row = cw.get(p["region"])
        if row is None:
            for k in out:
                out[k][2]["no crosswalk row"] = out[k][2].get("no crosswalk row", 0) + 1
            continue
        b, g = D.certain(row["brecke"]), D.certain(row["pages"])
        if b:
            out["war"][0][pid], out["war"][1][pid] = war_years(wars, b, floor), b
        else:
            out["war"][2]["ambiguous Brecke region"] = out["war"][2].get("ambiguous Brecke region", 0) + 1
        if g and g in temps:
            out["cold"][0][pid], out["cold"][1][pid] = cold_years(temps[g]), g
        else:
            why = "no PAGES 2k series" if not row["pages"] else "ambiguous PAGES 2k region"
            out["cold"][2][why] = out["cold"][2].get(why, 0) + 1
    return out


def one(pol, onsets, shocks, clusters, w=S.W, boot=S.BOOT, shuffles=S.SHUFFLES):
    panel, info = S.build(pol, onsets, shocks, clusters, w)
    r = S.read(panel, boot)
    fi = S.firings(panel)
    r["low_polities"] = S.block_low(fi, "polity", boot) if r["n"] >= S.MIN_N else None
    r.update(info, matched=S.matched(panel), rows=int(len(panel.y)))
    if shuffles:
        r["shuffled"] = S.shuffled(panel, shuffles, S.SEED, boot)
        if r["verdict"] == "passes" and not r["shuffled"]["timing_shown"]:
            r["verdict"] = "timing not shown"
    return r


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--log")
    ap.add_argument("--boot", type=int, default=S.BOOT)
    ap.add_argument("--shuffles", type=int, default=S.SHUFFLES)
    a = ap.parse_args()
    log = pathlib.Path(a.log or ROOT / "validation" / "logs" / f"exp_history_0134_1h_{dt.date.today()}.json")
    if log.exists():
        raise SystemExit(f"{log.name} exists: 1h is read once")
    base = D.root()
    allpol, cw, wars, temps = D.polities(base), D.crosswalk(), D.wars(base), D.climate(base)
    crises, strict = D.crises(base), D.crises(base, strict=True)
    with_crisis = {c["polity"] for c in crises}
    pol = {k: v for k, v in allpol.items() if k in with_crisis}
    ons, ons_p = onsets_of(crises), onsets_of(strict)
    out = {"order": "0134", "step": "1h", "date": str(dt.date.today()), "W": S.W, "eras": S.ERAS,
           "crisis_rows": len(crises), "status_counts": {s: sum(c["status"] == s for c in crises)
                                                       for s in ("present", "absent", "unknown")},
           "crisis_rows_no_year": sum(c["onset"] is None for c in crises),
           "crisis_polities": len(with_crisis), "crisis_polities_in_polaris": len(pol),
           "wars": {"rows": len(wars), "with_deaths": sum(w["deaths"] is not None for w in wars)},
           "pages2k_regions": {k: [min(v), max(v), len(v)] for k, v in temps.items()}, "kinds": {}}
    for floor, tag in ((DEATHS, ""), (None, "_floor32")):
        for kind, (shocks, clusters, left) in kinds(pol, cw, wars, temps, floor).items():
            if tag and kind != "war":
                continue
            name = kind + tag
            res = {"left_out": left, "line": one(pol, ons, shocks, clusters, S.W, a.boot,
                                                 a.shuffles if not tag else 0)}
            if not tag:
                res["P_alone"] = one(pol, ons_p, shocks, clusters, S.W, a.boot, 0)
                res["W10"] = one(pol, ons, shocks, clusters, 10, a.boot, 0)
                res["W50"] = one(pol, ons, shocks, clusters, 50, a.boot, 0)
            out["kinds"][name] = res
            print(name, res["line"]["verdict"], res["line"]["n"], res["line"]["pooled_skill"], flush=True)
    log.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("log", log)


if __name__ == "__main__":
    main()
