"""validation/exp_history_0134_1n.py -- order 0134, step 1n: the one lead 1m left, drought -> food prices (B2), on 1m's
scored records (Cowork, 2026-12-23, 17:16). Registered in the order before it runs.

    python -I validation/exp_history_0134_1n.py --count   # first: scored droughts with a price series; no effect
    python -I validation/exp_history_0134_1n.py --read    # once, only if the count is at least 15

1m's code and measure, nothing re-tuned: ``exp_history_0134_1m``'s load, parts, groups, windows (B2: m+1 to m+6
against m-6 to m-1, 2 and 4 months needed), clean baseline, common movement taken out, 10,000 circular shifts, the
country-block interval, the wrong place (the far country nearest in B1's share), the dose by band.

- **The count** (``--count``): the scored droughts whose B2 effect can be formed (the clean baseline kept, the
  window and baseline months there). It prints the count and the countries, never an effect. Fewer than 15:
  "not powered", and no read.
- **The verdict, three ways** (the learned effect is 1m's learning-half +0.066, read from 1m's log):
  - **passes:** the interval lies wholly above 0 (the learned sign), p <= 0.05, and the wrong place's interval
    holds 0;
  - **fails:** the interval holds 0 and lies wholly below +0.066; or it lies wholly below 0; or the wrong place's
    interval excludes 0 (not a local link);
  - **not powered:** the interval holds both 0 and +0.066.
- **The looks:** this lead was read in 1k (reversed, not powered), 1l (p 0.058) and 1m's learning half (p 0.046).
  This is its fourth look and its first on records unread for it. Read once: it closes drought -> prices for this
  data.

Writes ``validation/logs/history_1n_<count|read>_<date>.json``. Wired: STANDALONE.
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

import exp_history_0134_1m as M  # noqa: E402
import history_1m_epochs as E  # noqa: E402
import history_1m_series as S  # noqa: E402
import history_1m_shocks as K  # noqa: E402

__wiring__ = "STANDALONE"

PAIR, MIN_N = "drought -> B2", 15
LEARNED_LOG = ROOT / "validation" / "logs" / "history_1m_read_2026-12-23.json"


def scored(state):
    places, _left, shocks, grid, B, hit = state
    Bp = S.common_out(B["B2"][0], hit)
    P = M.parts(shocks, places, grid, "B2", M.first_month(B["B2"][0]))
    g = M.groups(shocks, grid, P["scored"], lambda s: s.kind == "drought")
    return Bp, g


def count(state) -> dict:
    """How many scored droughts can give a B2 effect, without forming the effect's mean."""
    places, _left, shocks, grid, B, hit = state
    Bp, g = scored(state)
    w = M.OUT["B2"]
    ex = {int(i) for *_x, idx in g for i in idx}
    others = M.others(grid, shocks, ex)
    n, countries = 0, set()
    for ci, s, _lo, _hi, _idx in g:
        ok = E.clean_mask(ci, s, others, len(grid.countries), grid.n_months, 6)
        e = E.effects(Bp, ci[ok], s[ok], w["win"], w["base"], w["need"])
        f = np.isfinite(e)
        n += int(f.sum())
        countries |= set(ci[ok][f].tolist())
    return {"candidates": sum(len(x[0]) for x in g), "with_effect": n, "countries": len(countries),
            "powered": n >= MIN_N}


def verdict(iv, p, learned, wp_iv) -> str:
    if iv[0] <= 0 <= iv[1] and iv[0] <= learned <= iv[1]:
        return "not powered"
    if iv[0] > 0 and p <= 0.05 and wp_iv is not None and wp_iv[0] <= 0 <= wp_iv[1]:
        return "passes"
    return "fails"


def read(state) -> dict:
    places, _left, shocks, grid, B, hit = state
    Bp, g = scored(state)
    learned = json.loads(LEARNED_LOG.read_text(encoding="utf-8"))["learning"][PAIR]["effect"]
    r = M.run(Bp, grid, shocks, g, M.OUT["B2"])
    out = M.public(r)
    if not r.get("n"):
        return dict(out, verdict="not powered (no effect formed)")
    raw_b1 = B["B1"][0]
    at = [(places.at[c][1], places.at[c][2]) if places.at[c][1] is not None else None for c in grid.countries]
    ci_, s_ = r["_c"], np.array([shocks[i].month for i in r["_i"]])
    far = E.wrong_place(ci_, s_, raw_b1, hit, np.isfinite(B["B2"][0]), at)
    ok = far >= 0
    w = M.OUT["B2"]
    ew = E.effects(Bp, far[ok], s_[ok], w["win"], w["base"], w["need"])
    f = np.isfinite(ew)
    wp = {"n": int(f.sum()), "none": int((~ok).sum())}
    if f.sum():
        wp.update(effect=float(ew[f].mean()), interval=E.blocks(ew[f], ci_[ok][f]))
    out["wrong_place"] = wp
    out["by_band"] = {bd: float(r["_e"][[shocks[i].band == bd for i in r["_i"]]].mean())
                      for bd in sorted({shocks[i].band for i in r["_i"]}, key=K.band_rank)}
    out["learned"] = learned
    out["verdict"] = verdict(r["interval"], r["p"], learned, wp.get("interval"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args()
    state = M.load()
    today = dt.date.today().isoformat()
    logs = ROOT / "validation" / "logs"
    c = count(state)
    res = {"order": "0134", "step": "1n", "pair": PAIR, "date": today, "count": c,
           "looks": "1k (reversed, not powered), 1l (p 0.058), 1m learning (p 0.046); this is the fourth"}
    if a.read:
        res["read"] = read(state) if c["powered"] else {"verdict": "not powered (fewer than 15)"}
    name = "read" if a.read else "count"
    (logs / f"history_1n_{name}_{today}.json").write_text(M.dumps(res), encoding="utf-8")
    print(M.dumps(res))


if __name__ == "__main__":
    main()
