"""validation/exp_history_0134_1m.py -- order 0134, step 1m: modern shocks nobody chose, outcomes as amounts (Build
4q; Nick's yes, Cowork's approval with two additions, 2026-12-23, 15:17).

    python validation/exp_history_0134_1m.py --manifest   # committed before the read; reads no effect
    python validation/exp_history_0134_1m.py --read       # the one read

Data under ``$CUBBY_WORLDS``: ``gdelt1/counts1.sqlite`` (B1, GDELT 1.0; ``cascades/events.sqlite`` for the places), ``wfp/`` (B2, the yearly files 1990-2023),
``emdat/public_emdat_2026-12-21.xlsx`` (Nick's personal licence: the log holds results only), HazEL's earthquakes
and eruptions. The parts, windows and lines are Build 4q's and its Acceptance block's; each module's docstring
holds its own rules (``history_1m_shocks``, ``history_1m_series``, ``history_1m_epochs``).

Wired: STANDALONE.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import pathlib
import sys
from collections import Counter

for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "6")

import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import history_1m_epochs as E  # noqa: E402
import history_1m_series as S  # noqa: E402
import history_1m_shocks as K  # noqa: E402
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

LEARN_END = S.month_of(2019, 12)
SCORE_FROM = S.month_of(2020, 1)
OUT = {"B1": {"win": (0, 1), "base": (-6, -1), "need": (2, 4), "min": 0.10},
       "B2": {"win": (1, 6), "base": (-6, -1), "need": (2, 4), "min": 0.02}}
NEG = {"win": (-3, -1), "base": (-9, -4), "need": (2, 4), "back": 9}


def load():
    base = expand("$CUBBY_WORLDS")
    places = K.Places(f"{base}/cascades/events.sqlite")
    left = Counter()
    shocks = K.emdat(f"{base}/emdat/public_emdat_2026-12-21.xlsx", places, left) + K.hazel(base, places, left)
    grid = S.Grid(places.at)
    b1, b1_info = S.b1(f"{base}/gdelt1/counts1.sqlite", grid)  # GDELT 1.0, 1979-2023 (Cowork, 15:47)
    b1_info["source"] = "GDELT 1.0 (hsilvosa/gdelt-events snapshot; cite the GDELT Project)"
    files = sorted(f for f in glob.glob(f"{base}/wfp/wfp_food_prices_global_*.csv") if int(f[-8:-4]) <= 2023)
    b2, b2_info = S.b2(files, {v: k for k, v in places.iso3.items()}, grid)
    b2_info["files"] = [pathlib.Path(f).name for f in files]
    hit = S.hit(grid, shocks)
    return places, left, shocks, grid, {"B1": (b1, b1_info), "B2": (b2, b2_info)}, hit


def first_month(a):
    cols = np.where(np.isfinite(a).any(axis=0))[0]
    return S.M0 + int(cols[0])


def parts(shocks, places, grid, out, first):
    """{part: [(shock indices, lo, hi)]} for an outcome: its valid start months by part."""
    w0, w1 = OUT[out]["win"]
    learn = (first + 6, LEARN_END - w1)
    years = (SCORE_FROM, S.M1 - w1)

    def pick(lo, hi, held):
        return [i for i, s in enumerate(shocks) if s.fips in grid.ix and lo <= s.month <= hi
                and K.held_out(places.key(s.fips)) == held]
    return {"learning": [(pick(*learn, False), *learn)],
            "scored": [(pick(*years, False) + pick(*years, True), *years), (pick(*learn, True), *learn)]}


def groups(shocks, grid, spec, keep):
    g = []
    for idx, lo, hi in spec:
        idx = np.array([i for i in idx if keep(shocks[i])], dtype=int)
        ci = np.array([grid.ix[shocks[i].fips] for i in idx], dtype=int)
        s = np.array([shocks[i].month for i in idx], dtype=int)
        g.append((ci, s, lo, hi, idx))
    return g


def others(grid, shocks, exclude):
    p = np.zeros((len(grid.countries), grid.n_months))
    for i, s in enumerate(shocks):
        t = s.month - S.M0
        if i not in exclude and s.fips in grid.ix and 0 <= t < grid.n_months:
            p[grid.ix[s.fips], t] += 1
    return p


def run(b, grid, shocks, g, w, back=6, draws=E.DRAWS):
    ex = {int(i) for *_x, idx in g for i in idx}
    r = E.test(b, g, w["win"], w["base"], w["need"], others(grid, shocks, ex), back, len(grid.countries), draws=draws)
    return r


def dumps(obj) -> str:
    """JSON with numpy's scalars and arrays as Python's (the first run of the read failed here, writing its log,
    before printing anything: a numpy bool)."""
    def plain(o):
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(f"{type(o).__name__} is not JSON serializable")
    return json.dumps(obj, indent=1, ensure_ascii=False, default=plain)


def public(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


def bh(ps: dict, q=0.1) -> set:
    items = sorted(ps.items(), key=lambda x: x[1])
    m, keep = len(items), 0
    for rank, (_k, p) in enumerate(items, 1):
        if p <= q * rank / m:
            keep = rank
    return {k for k, _p in items[:keep]}


def manifest(path):
    places, left, shocks, grid, B, hit = load()
    man = {"order": "0134", "step": "1m", "date": dt.date.today().isoformat(), "reads": "no window mean, no effect",
           "shocks": dict(Counter(s.kind for s in shocks)), "left_out": {f"{k}: {r}": n for (k, r), n in left.items()},
           "unmatched_names": dict(places.unmatched.most_common()),
           "held_out_countries": sorted(places.key(f) for f in grid.countries if K.held_out(places.key(f))),
           "countries": len(grid.countries), "outcomes": {}}
    for out, (a, info) in B.items():
        first = first_month(a)
        man["outcomes"][out] = dict(info, first=S.label(first), last=S.label(S.M1),
                                    countries_with_values=int(np.isfinite(a).any(axis=1).sum()))
        for part, spec in parts(shocks, places, grid, out, first).items():
            for kind in K.KINDS:
                g = groups(shocks, grid, spec, lambda s: s.kind == kind)
                ex = {int(i) for *_x, idx in g for i in idx}
                o = others(grid, shocks, ex)
                n = sum(len(x[0]) for x in g)
                kept = sum(int(E.clean_mask(ci, s, o, len(grid.countries), grid.n_months, 6).sum()) for ci, s, *_r in g)
                man["outcomes"][out].setdefault("shocks", {})[f"{kind}, {part}"] = {"candidates": n, "clean": kept}
    first_b1 = first_month(B["B1"][0])
    learn = parts(shocks, places, grid, "B1", first_b1)["learning"]
    man["positive_control_by_decade"] = {}
    for lo, hi, name in decades(first_b1):
        spec = [([i for i in learn[0][0] if lo <= shocks[i].month <= hi], lo, hi)]
        g = groups(shocks, grid, spec, lambda s: s.band in K.TOP2)
        o = others(grid, shocks, {int(i) for *_x, idx in g for i in idx})
        man["positive_control_by_decade"][name] = {
            "candidates": sum(len(x[0]) for x in g),
            "clean": sum(int(E.clean_mask(ci, s, o, len(grid.countries), grid.n_months, 6).sum()) for ci, s, *_r in g)}
    man["wrong_place"] = "drawn at the read by the fixed rule (it reads B1's level in the 12 months before)"
    path.write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(man, indent=1, ensure_ascii=False)[:4000])


def decades(first):
    """The learning part's decades, beside the positive control (Cowork, 15:47: "the early decades are thin")."""
    out, lo = [], first + 6
    for y0, y1 in ((1979, 1989), (1990, 1999), (2000, 2009), (2010, 2019)):
        a, b = max(lo, S.month_of(y0, 1)), min(LEARN_END - OUT["B1"]["win"][1], S.month_of(y1, 12))
        if a <= b:
            out.append((a, b, f"{y0}-{y1}"))
    return out


def read(path, draws=E.DRAWS):
    places, left, shocks, grid, B, hit = load()
    Bp = {o: S.common_out(a, hit) for o, (a, _i) in B.items()}
    res = {"order": "0134", "step": "1m", "date": dt.date.today().isoformat(), "learning": {}, "scored": {}}
    first = {o: first_month(B[o][0]) for o in B}
    P = {o: parts(shocks, places, grid, o, first[o]) for o in B}
    learned = {}
    for o in B:
        for kind in K.KINDS:
            r = run(Bp[o], grid, shocks, groups(shocks, grid, P[o]["learning"], lambda s, k=kind: s.kind == k), OUT[o],
                    draws=draws)
            learned[f"{kind} -> {o}"] = r
            res["learning"][f"{kind} -> {o}"] = public(r)
    pos = run(Bp["B1"], grid, shocks, groups(shocks, grid, P["B1"]["learning"], lambda s: s.band in K.TOP2),
              OUT["B1"], draws=draws)
    res["positive_control"] = dict(public(pos), passes=pos.get("n", 0) > 0 and pos["effect"] > 0 and pos["p"] <= 0.05
                                   and pos["interval"][0] > 0)
    res["positive_control_by_decade"] = {}  # beside, not lined
    for lo, hi, name in decades(first["B1"]):
        spec = [([i for i in P["B1"]["learning"][0][0] if lo <= shocks[i].month <= hi], lo, hi)]
        r = run(Bp["B1"], grid, shocks, groups(shocks, grid, spec, lambda s: s.band in K.TOP2), OUT["B1"], draws=draws)
        res["positive_control_by_decade"][name] = public(r)
    res["negative_control"] = {}
    for o in B:
        lo, hi = first[o] + 9, LEARN_END
        spec = [([i for i, s in enumerate(shocks) if s.fips in grid.ix and lo <= s.month <= hi
                  and not K.held_out(places.key(s.fips))], lo, hi)]
        r = run(Bp[o], grid, shocks, groups(shocks, grid, spec, lambda s: s.kind == "earthquake"), NEG,
                back=NEG["back"], draws=draws)
        res["negative_control"][f"-> earthquake, {o}"] = dict(public(r), false_find=r.get("n", 0) > 0 and r["p"] <= 0.05)
    ps = {k: r["p"] for k, r in learned.items() if r.get("n")}
    chosen = bh(ps)
    res["bh_chosen"] = sorted(chosen)
    raw_b1 = B["B1"][0]
    at = [(places.at[c][1], places.at[c][2]) if places.at[c][1] is not None else None for c in grid.countries]
    for key in sorted(chosen):
        kind, o = key.split(" -> ")
        r = run(Bp[o], grid, shocks, groups(shocks, grid, P[o]["scored"], lambda s, k=kind: s.kind == k), OUT[o],
                draws=draws)
        out = public(r)
        if r.get("n"):
            sign = np.sign(learned[key]["effect"])
            ci_, s_ = r["_c"], np.array([shocks[i].month for i in r["_i"]])
            far = E.wrong_place(ci_, s_, raw_b1, hit, np.isfinite(B[o][0]), at)
            ok = far >= 0
            ew = E.effects(Bp[o], far[ok], s_[ok], OUT[o]["win"], OUT[o]["base"], OUT[o]["need"])
            f = np.isfinite(ew)
            wp = {"n": int(f.sum()), "none": int((~ok).sum())}
            if f.sum():
                wp.update(effect=float(ew[f].mean()), interval=E.blocks(ew[f], ci_[ok][f]))
            out["wrong_place"] = wp
            out["by_band"] = {bd: float(r["_e"][[shocks[i].band == bd for i in r["_i"]]].mean())
                              for bd in sorted({shocks[i].band for i in r["_i"]}, key=K.band_rank)}
            iv = r["interval"]
            out["passes"] = bool(np.sign(r["effect"]) == sign and r["p"] <= 0.05 and (iv[0] > 0 or iv[1] < 0)
                                 and sign * r["effect"] >= OUT[o]["min"]
                                 and wp.get("interval", [1, 1])[0] <= 0 <= wp.get("interval", [-1, -1])[1])
            bands = [v for bd, v in out["by_band"].items() if bd != "none"]
            out["weaker"] = len(bands) > 1 and sign * bands[-1] <= sign * bands[0]
        res["scored"][key] = out
    res["read_before"] = ("B1 is GDELT 1.0, never read for a link; 2.0's months 2017-2023 were read in 1b-1g as "
                          "yes/no root events, another source and another measure")
    path.write_text(dumps(res), encoding="utf-8")
    print(dumps(res))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", action="store_true")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args()
    today = dt.date.today().isoformat()
    logs = ROOT / "validation" / "logs"
    if a.manifest:
        manifest(logs / f"history_1m_manifest_{today}.json")
    if a.read:
        read(logs / f"history_1m_read_{today}.json")


if __name__ == "__main__":
    main()
