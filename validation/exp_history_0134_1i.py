"""validation/exp_history_0134_1i.py -- order 0134, step 1i, the one read: do events of one kind lead events of
another, at the same place or one joined by the place tables, on years and places never learned from?

    python validation/exp_history_0134_1i.py [--manifest validation/logs/history_1i_manifest_2026-12-23.json]
                                             [--log <path>] [--boot 1000] [--shuffles 100]

The pairs, cuts and held-out places are the manifest's (Cowork's go, 2026-12-23 11:13); the forecasts are
``history_1i_model``'s. Year links are tried in two windows (short: lags 0-2; long: 3-10); era links at the
manifest's lags. Every tried test enters one Benjamini-Hochberg family (q = 0.1). A link passes (Acceptance, 1i) if
it is kept; has at least 20 B events in its window on the scored part (an era link: 20 scored place-transitions
with B); has skill of at least 0.05 over the own-past baseline; has the 2.5th percentile of the block bootstrap
over places above 0; keeps its sign; and fewer than 5 of 100 shuffled draws (an era link: also of 100 spatial-noise
draws) pass. A draw passes when it reaches the scored part of the line (skill 0.05, 20 events, its own sign kept).

The log holds counts and scores only: no value from any source, no name of a crisis.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1i_beside as Bs  # noqa: E402
import history_1i_events as E  # noqa: E402
import history_1i_manifest as M  # noqa: E402
import history_1i_model as K  # noqa: E402

__wiring__ = "STANDALONE"

Q, SKILL, MIN_EVENTS, DRAW_LIMIT, NOISE_KM = 0.1, 0.05, 20, 5, 1000.0
BRECKE_XY = {"1": (40, -95), "2": (-15, -60), "3": (48, 5), "4": (50, 25), "5": (30, 45), "6": (28, 10),
             "7": (5, 0), "8": (-5, 30), "9": (40, 65), "10": (22, 80), "11": (5, 110), "12": (35, 110)}
PAGES_XY = {"Arctic": (75, 0), "Europe": (50, 15), "Asia": (40, 90), "North America": (45, -100),
            "South America": (-25, -65), "Australasia": (-30, 140), "Antarctica": (-80, 0)}


class Read:
    def __init__(self, base: pathlib.Path, manifest: dict):
        self.base, self.man = base, manifest
        self.ev, self.P = E.load(base), E.Places()
        self.ev["earthquake"] = Bs.earthquakes(base)
        held = manifest["held_out"]["by_unit"]
        self.held = {"country": {n for g in held["country"] for n in g}, "brecke": set(held["brecke_region"]),
                     "pages": set(held["pages2k_region"]), "nada": set(held["nada_region"]), "world": set()}
        names = sorted(set(self.P.pt) | {p for k in E.COUNTRY_KINDS for p in self.ev[k]})
        self.group = {n: "+".join(g) for g in M.units(names) for n in g}
        self.brows: dict = {}
        self.xy = {b["place"]: ((b["lat_s"] + b["lat_n"]) / 2, (b["lon_w"] + b["lon_e"]) / 2) for b in M.O.boxes()}

    def meta(self, kb: str, q: str) -> tuple[bool, str]:
        u = self.P.unit(kb, q)
        return q in self.held[u], (self.group.get(q, q) if u == "country" else q)

    def _b(self, kb, q):
        if (kb, q) not in self.brows:
            self.brows[(kb, q)] = K.b_rows(*self.ev[kb][q])
        return self.brows[(kb, q)]

    def rows(self, ka, kb, lags, cut, k_shift=None):
        cols = {c: [] for c in ("own", "era", "a", "y", "learn", "block", "place", "t")}
        for q in self.ev[kb]:
            src = [self.ev[ka][p] for p in self.P.sources(ka, self.ev[ka], kb, q)]
            if not src:
                continue
            if k_shift is not None:
                src = K.shift(src, k_shift)
            held, block = self.meta(kb, q)
            for t, own, era, o in self._b(kb, q):
                aw = K.a_window(src, t, lags)
                if aw is None:
                    continue
                for c, v in (("own", own), ("era", era), ("a", aw), ("y", o), ("learn", (not held) and t < cut),
                             ("block", block), ("place", q), ("t", t)):
                    cols[c].append(v)
        return {c: np.array(v, dtype=bool if c == "learn" else None) for c, v in cols.items()}

    def era_rows(self, ka, kb, lag, a_override=None):
        out = {c: [] for c in ("b0", "m", "a", "y", "learn", "block", "place", "e")}
        rates = {q: [K.era_rate(*self.ev[kb][q], e) for e in range(len(K.ERAS))] for q in self.ev[kb]}
        mean = [np.mean([r[e] for r in rates.values() if r[e] is not None] or [np.nan]) for e in range(len(K.ERAS))]
        for q in self.ev[kb]:
            srcs = self.P.sources(ka, self.ev[ka], kb, q)
            if not srcs:
                continue
            ue = set().union(*[self.ev[ka][p][0] for p in srcs])
            uc = set().union(*[self.ev[ka][p][1] for p in srcs])
            ar = a_override[q] if a_override else [K.era_rate(ue, uc, e) for e in range(len(K.ERAS))]
            held, block = self.meta(kb, q)
            for e in range(len(K.ERAS) - lag):
                b0, y, a = rates[q][e], rates[q][e + lag], ar[e]
                if None in (b0, y, a):
                    continue
                for c, v in (("b0", b0), ("m", mean[e]), ("a", a), ("y", y), ("block", block), ("place", q),
                             ("learn", (not held) and K.ERAS[e + lag][0] < 1600), ("e", e)):
                    out[c].append(v)
        return {c: np.array(v, dtype=bool if c == "learn" else None) for c, v in out.items()}

    def era_a(self, ka, kb):
        """A's era rates per B place, as used by era_rows (for the shuffled and spatial-noise draws)."""
        out = {}
        for q in self.ev[kb]:
            srcs = self.P.sources(ka, self.ev[ka], kb, q)
            if srcs:
                ue = set().union(*[self.ev[ka][p][0] for p in srcs])
                uc = set().union(*[self.ev[ka][p][1] for p in srcs])
                out[q] = [K.era_rate(ue, uc, e) for e in range(len(K.ERAS))]
        return out

    def coord(self, kb, q):
        u = self.P.unit(kb, q)
        return {"brecke": BRECKE_XY, "pages": PAGES_XY}.get(u, self.xy).get(q, (0.0, 0.0))


def bh(ps: list[float], q: float = Q) -> list[bool]:
    m = len(ps)
    order = np.argsort(ps)
    ok = [False] * m
    last = -1
    for rank, i in enumerate(order, 1):
        if ps[i] <= q * rank / m:
            last = rank
    for rank, i in enumerate(order, 1):
        ok[i] = rank <= last
    return ok


def draw_passes(r: dict) -> bool:
    return bool(r.get("fit") and r.get("skill") is not None and r["skill"] >= SKILL
                and r.get("events_in_window", r.get("scored_with_event", 0)) >= MIN_EVENTS
                and r.get("scored_sign") == r.get("sign"))


def spatial_draw(read, ka, kb, rng):
    a = read.era_a(ka, kb)
    qs = sorted(a)
    if len(qs) < 2:
        return a
    xy = np.radians([read.coord(kb, q) for q in qs])
    lat, lon = xy[:, 0][:, None], xy[:, 1][:, None]
    d = 6371 * np.arccos(np.clip(np.sin(lat) * np.sin(lat.T) + np.cos(lat) * np.cos(lat.T) *
                                 np.cos(lon - lon.T), -1, 1))
    chol = np.linalg.cholesky(np.exp(-d / NOISE_KM) + 1e-6 * np.eye(len(qs)))
    out = {q: list(v) for q, v in a.items()}
    for e in range(len(K.ERAS)):
        have = [i for i, q in enumerate(qs) if a[q][e] is not None]
        if len(have) < 2:
            continue
        vals = np.array([a[qs[i]][e] for i in have])
        z = (chol @ rng.standard_normal(len(qs)))[have]
        z = (z - z.mean()) / (z.std() or 1)
        for i, v in zip(have, vals.mean() + z * vals.std()):
            out[qs[i]][e] = float(v)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default=str(ROOT / "validation" / "logs" / "history_1i_manifest_2026-12-23.json"))
    ap.add_argument("--log", default=str(ROOT / "validation" / "logs" /
                                         f"history_1i_read_{dt.date.today().isoformat()}.json"))
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--shuffles", type=int, default=100)
    a = ap.parse_args()
    man = json.loads(pathlib.Path(a.manifest).read_text(encoding="utf-8"))
    rd = Read(D.root(), man)
    tests, fam = {}, []
    for pair, c in man["pairs"].items():
        if not c["tried"]:
            continue
        ka, kb = pair.split("->")
        for wname, lags in K.WINDOWS.items():
            tests[f"{pair}|{wname}"] = ("year", ka, kb, lags, c["cut"], K.year_link(rd.rows(ka, kb, lags, c["cut"])))
    era_untried = {}
    for pair, lags in man["era_pairs"].items():
        ka, kb = pair.split("->")
        for lag in lags:
            r = K.era_link(rd.era_rows(ka, kb, lag))
            (tests.__setitem__(f"{pair}|era{lag}", ("era", ka, kb, lag, None, r)) if r["fit"]
             else era_untried.__setitem__(f"{pair}|era{lag}", r))
    names = list(tests)
    kept = dict(zip(names, bh([tests[n][5]["p"] for n in names])))
    rng = np.random.default_rng(0)
    ctx = Bs.Contexts(rd.base, rd.ev, rd.P)
    links = {}
    for n in names:
        kind, ka, kb, lw, cut, r = tests[n]
        rec = {k: v for k, v in r.items() if k not in ("f", "b", "o", "block")}
        rec["kept"] = kept[n]
        if kept[n] and r.get("skill") is not None:
            rec["boot_low"] = K.block_low(r["f"], r["b"], r["o"], r["block"], a.boot)
            if kind == "year":
                ks = rng.integers(11, 500, a.shuffles)
                rec["shuffles_pass"] = sum(draw_passes(K.year_link(rd.rows(ka, kb, lw, cut, int(k)))) for k in ks)
            else:
                base_a = rd.era_a(ka, kb)
                sh = 0
                for _ in range(a.shuffles):
                    ov = {q: list(np.roll(np.array(v, object), int(rng.integers(1, len(v))))) for q, v in base_a.items()}
                    sh += draw_passes(K.era_link(rd.era_rows(ka, kb, lw, ov)))
                rec["shuffles_pass"] = sh
                rec["noise_pass"] = sum(draw_passes(K.era_link(rd.era_rows(ka, kb, lw, spatial_draw(rd, ka, kb, rng))))
                                        for _ in range(a.shuffles))
            need = r.get("events_in_window", r.get("scored_with_event", 0))
            rec["pass"] = bool(need >= MIN_EVENTS and r["skill"] >= SKILL and (rec["boot_low"] or -1) > 0
                               and r.get("scored_sign") == r["sign"] and rec["shuffles_pass"] < DRAW_LIMIT
                               and rec.get("noise_pass", 0) < DRAW_LIMIT)
            if rec["pass"] and kind == "year":
                rows = rd.rows(ka, kb, lw, cut)
                sc = ~rows["learn"]
                rec["contexts"] = Bs.context_split(r, [ctx.flags(kb, q, int(t)) for q, t in
                                                       zip(rows["place"][sc], rows["t"][sc])])
        else:
            rec["pass"] = False
        links[n] = rec
    beside = {}
    for ka in ("eruption", "cold", "war", "drought", "harvest", "price", "death", "trade"):
        first = min(min(c) for _, c in rd.ev[ka].values() if c)
        for wname, lags in K.WINDOWS.items():
            rows = rd.rows(ka, "earthquake", lags, 10 ** 6)
            ys = sorted(set(rows["t"].tolist())) if len(rows["t"]) else []
            cut = 1800 if first < 1700 else (ys[int(0.6 * len(ys))] if ys else 0)
            r = K.year_link(rd.rows(ka, "earthquake", lags, cut))
            beside[f"{ka}->earthquake|{wname}"] = {k: v for k, v in r.items() if k not in ("f", "b", "o", "block")}
    bk = dict(zip(list(beside), bh([v["p"] for v in beside.values()])))
    for n, v in beside.items():
        v["kept"] = bk[n]
        v["reaches_scored_line"] = bool(bk[n] and draw_passes(v))
    pos = links.get("eruption->cold|short", {})
    neg = [n for n in links if n.split("|")[0].endswith("->eruption")]
    out = {"order": "0134", "step": "1i", "date": dt.date.today().isoformat(), "manifest": pathlib.Path(a.manifest).name,
           "tests_tried": len(names), "year_tests": sum(t[0] == "year" for t in tests.values()),
           "era_tests_tried": sum(t[0] == "era" for t in tests.values()), "era_not_tried": era_untried,
           "kept_bh": sum(kept.values()), "passing": sorted(n for n, v in links.items() if v["pass"]),
           "positive_control": {"link": "eruption->cold|short", "pass": pos.get("pass"), "record": pos},
           "negative_control": {"tests": len(neg), "passing": sorted(n for n in neg if links[n]["pass"])},
           "earthquakes_beside": {"tests": len(beside), "kept": sum(bk.values()),
                                  "reaching_scored_line": sorted(n for n, v in beside.items() if v["reaches_scored_line"]),
                                  "tests_detail": beside},
           "cases": Bs.cases(rd.ev, links), "links": links}
    pathlib.Path(a.log).write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)),
                                   encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("tests_tried", "year_tests", "era_tests_tried", "kept_bh", "passing")}, indent=1))
    print("positive control passes:", pos.get("pass"), "| negative control passing:", out["negative_control"]["passing"])


if __name__ == "__main__":
    main()
