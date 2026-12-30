"""validation/history_1i_beside.py -- order 0134, step 1i: what the read reports beside its line.

- ``earthquakes``: NCEI's significant earthquakes placed in the drought places (outline or rectangle), as a second
  negative control (Cowork, 10:53): people cause no earthquake, so a link into them that passes shows recording
  bias. The catalogue is not complete, so its "no" years are an assumption made only for this check: covered
  1-2020.
- ``contexts``: for a passing year link, the scored rows split three ways (Build 4m): grain imports that year (a
  Mitchell C10 import value above 0 at the place), at war (a Brecke conflict of 1,000 deaths starting in the
  place's region in t-4 .. t), a crisis onset in the 20 years before (CrisisDB, beside, in the place's Seshat
  regions).
- ``cases``: H1i-a (Laki 1783, France) and H1i-b (1845, Ireland), as facts in the data and the links that cover them.
"""
from __future__ import annotations

import glob
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1i_model as K  # noqa: E402
import history_1i_older as O  # noqa: E402
import ne_outlines  # noqa: E402

__wiring__ = "STANDALONE"


def earthquakes(base: pathlib.Path) -> dict[str, tuple[set, set]]:
    pts = []
    for f in sorted(glob.glob(str(base / "older_1i" / "hazel" / "earthquakes_p*.json"))):
        for it in json.load(open(f, encoding="utf-8"))["items"]:
            if it.get("year") is not None and it.get("latitude") is not None and it.get("longitude") is not None:
                pts.append((int(it["year"]), float(it["longitude"]), float(it["latitude"])))
    shapes = ne_outlines.load(base / O.OUTLINES)
    cov = set(range(1, 2021))
    out = {}
    for b in O.boxes():
        if b["shape"] == "outline":
            polys = [p for n in b["outline"].split("+") for p in shapes[n]]
            ys = {y for y, lo, la in pts if ne_outlines.inside(polys, lo, la)}
        else:
            ys = {y for y, lo, la in pts if O._inside(b, la, lo)}
        out[b["place"]] = (ys & cov, cov)
    return out


def _imports(base: pathlib.Path) -> dict[str, set[int]]:
    import history_1i_manifest as M
    out: dict[str, set[int]] = {}
    for line in open(base / M.SERIES, encoding="utf-8"):
        s = json.loads(line)
        if s["table"] == "C10" and s["sub"] == "I":
            out.setdefault(s["country"], set()).update(int(y) for y, v in s["values"].items() if float(v) > 0)
    return out


def _onsets(base: pathlib.Path) -> dict[str, set[int]]:
    out: dict[str, set[int]] = {}
    for c in D.crises(base):
        if c["region"] and c["onset"] is not None:
            out.setdefault(c["region"], set()).add(c["onset"])
    return out


class Contexts:
    def __init__(self, base: pathlib.Path, ev: dict, places):
        self.imp, self.ons, self.war, self.P = _imports(base), _onsets(base), ev["war"], places

    def _seshat(self, unit: str, q: str) -> set[str]:
        if unit == "country":
            return {self.P.pt.get(q, {}).get("seshat_region", "")} - {""}
        if unit == "nada":
            return {q}
        col = "brecke" if unit == "brecke" else "pages"
        return {s for s, r in self.P.cw.items() if D.certain(r[col]) == q}

    def flags(self, kb: str, q: str, t: int) -> dict[str, bool]:
        u = self.P.unit(kb, q)
        br = [q] if u == "brecke" else self.P.sources("war", self.war, kb, q)
        return {"imports": t in self.imp.get(q, set()),
                "war": any(y in self.war[r][0] for r in br if r in self.war for y in range(t - 4, t + 1)),
                "crisis_20y": any(y in self.ons.get(s, set()) for s in self._seshat(u, q) for y in range(t - 20, t))}


def context_split(res: dict, flags: list[dict]) -> dict:
    out = {}
    for c in ("imports", "war", "crisis_20y"):
        m = np.array([f[c] for f in flags], bool)
        for name, sel in ((c, m), ("not_" + c, ~m)):
            s = K.skill(res["f"][sel], res["b"][sel], res["o"][sel]) if sel.any() else None
            out[name] = {"rows": int(sel.sum()), "events": int(res["o"][sel].sum()), "skill": s}
    return out


def cases(ev: dict, links: dict) -> dict:
    def has(kind, place, years):
        e, c = ev[kind].get(place, (set(), set()))
        return {"covered": sorted(y for y in years if y in c), "events": sorted(y for y in years if y in e)}
    passing = {k for k, v in links.items() if v.get("pass")}
    return {
        "H1i-a": {"eruption_1783": has("eruption", "N", [1783]), "cold_Europe_1783_1786": has("cold", "Europe",
                  range(1783, 1787)), "harvest_France_1783_1789": has("harvest", "France", range(1783, 1790)),
                  "crisis": "beside (CrisisDB is a selection)", "France": "held out: scored only",
                  "links_covering": sorted(k for k in passing if k.startswith(("eruption->cold", "cold->harvest",
                                                                               "eruption->harvest")))},
        "H1i-b": {"harvest_Ireland_1845_1849": has("harvest", "Ireland", range(1845, 1850)),
                  "death_Ireland_1845_1849": has("death", "Ireland", range(1845, 1850)),
                  "verdict": "cannot be read: Mitchell's Irish potatoes from 1847, deaths from 1864"},
    }
