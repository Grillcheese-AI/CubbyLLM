"""validation/cascades_burst_check_0134.py -- order 0134, step 1: do the learned links say "A sets off B", or only "where
anything is reported, more is reported nearby soon" (news coming in bursts)? Reads the training years only.

    python validation/cascades_burst_check_0134.py [--store <events.sqlite>] [--links <links_learned.jsonl>]
        [--cutoff 2024-01-01] [--first-day 2015-02-18]

For every learned link (A kind in a country -> B kind in it, within L days and D km), on the data reported before the
cutoff (the data it was learned on), three rates over evenly spaced samples of 200 happenings, as ``mine`` reads them:

- ``p_a``: B follows an A happening (the link's own rate, read again);
- ``p_any``: B follows a happening of *any* kind in the same country (A's kind ignored);
- ``base``: B in the control windows before the A happenings (the base rate the link was learned against).

A link whose A adds nothing beyond "something happened here" has ``p_a`` near ``p_any``. Kept against ``p_any`` by
mining's own rules (gap >= 0.05, z >= 3.5) means A's kind carries something a burst alone does not.

Writes ``validation/logs/cascades_burst_check_0134_<date>.json``. Never reads 2024 or 2025.

Wired: STANDALONE (a check).
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubbyllm.cascades import mine  # noqa: E402
from cubbyllm.cascades.event import day_of  # noqa: E402
from cubbyllm.cascades.frame import Frame  # noqa: E402
from cubbyllm.cascades.record import control_shifts  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402

__wiring__ = "STANDALONE"
UTC = dt.timezone.utc


def rates(miner: mine.Miner, ix: np.ndarray, with_controls: bool) -> tuple:
    """(followed[nD, nK, nL], n, control hits[nD, nK, nL], control windows[nL]) over a sample of ``ix``."""
    f, a_ix = miner.f, mine._sample(ix, mine.SAMPLE)
    nD, nK, nL = len(mine.KMS), len(miner.kinds), len(mine.LAGS)
    hit, chit, cn = np.zeros((nD, nK, nL)), np.zeros((nD, nK, nL)), np.zeros(nL)
    for i in a_ix:
        a = f.h[i]
        minlag = miner.search(a, 0)[0]
        for li, L in enumerate(mine.LAGS):
            hit[:, :, li] += minlag <= L
            if with_controls:
                for sh in control_shifts(L):
                    if f.covered(a, sh):
                        chit[:, :, li] += miner.search(a, sh)[0] <= L
                        cn[li] += 1
    return hit, len(a_ix), chit, cn


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store")
    ap.add_argument("--links")
    ap.add_argument("--cutoff", default="2024-01-01")
    ap.add_argument("--first-day", default="2015-02-18")
    a = ap.parse_args()
    t0 = time.time()
    store = EventStore(a.store) if a.store else EventStore()
    links = [json.loads(x) for x in pathlib.Path(a.links or store.path.parent / "links_learned.jsonl")
             .read_text(encoding="utf-8").splitlines() if x.strip()]
    cut = dt.datetime.fromisoformat(a.cutoff).replace(tzinfo=UTC)
    miner = mine.Miner(Frame.from_store(store, cut, mine.MIN_SOURCES, day_of(dt.date.fromisoformat(a.first_day))), cut)
    pats = miner.patterns()
    print(f"frame and patterns: {time.time() - t0:.0f} s", flush=True)
    kidx = {k: i for i, k in enumerate(miner.kinds)}
    closed = miner.f.day.astype(np.int64) + max(mine.LAGS) < miner.cut_day
    any_cache: dict[str, tuple] = {}
    own_cache: dict[tuple, tuple] = {}
    rows = []
    for n, l in enumerate(links):
        ka, country, kb = l["a"]["kinds"][0], l["a"]["place"], l["b"]["kinds"][0]
        di, li, k = mine.KMS.index(l["km"]), mine.LAGS.index(l["lag"]), kidx[kb]
        if (ka, country) not in own_cache:
            own_cache[(ka, country)] = rates(miner, pats[(ka, country)], True)
        if country not in any_cache:
            every = miner.f.in_country(country, -(1 << 30), 1 << 30)
            any_cache[country] = rates(miner, every[closed[every]], False)
        hit, na, chit, cn = own_cache[(ka, country)]
        ahit, nany = any_cache[country][:2]
        p_a, p_any = hit[di, k, li] / na, ahit[di, k, li] / nany
        base = (chit[di, k, li] + 0.5) / (cn[li] + 1.0)
        z_any = (p_a - p_any) / math.sqrt(max(p_any * (1 - p_any), 1e-9) / na)
        rows.append((kb, p_a, p_any, base, p_a - p_any >= mine.MIN_GAP and z_any >= mine.Z_MIN,
                     round(p_a, 4) == l["p"] and round(base, 4) == l["base"]))
        if n % 2000 == 0:
            print(f"  {n}/{len(links)} links ({time.time() - t0:.0f} s)", flush=True)
    p_a, p_any, base = (np.array([r[i] for r in rows]) for i in (1, 2, 3))
    q = lambda v: [round(float(x), 3) for x in np.percentile(v, (25, 50, 75))]
    beyond = collections.Counter(r[0] for r in rows if r[4])
    out = {"links": len(rows), "cutoff": a.cutoff, "sample_per_rate": mine.SAMPLE,
           "p_a": q(p_a), "p_any": q(p_any), "base": q(base),
           "gap_a_over_base": q(p_a - base), "gap_a_over_any": q(p_a - p_any),
           "share_any_explains_half": round(float(np.mean((p_any - base) >= 0.5 * (p_a - base))), 3),
           "read_again_as_learned": int(sum(r[5] for r in rows)),       # p and base equal mining's own: a check
           "kept_against_any": int(sum(r[4] for r in rows)),
           "kept_against_any_by_b_kind": dict(sorted(beyond.items())),
           "wall_s": round(time.time() - t0, 1)}
    log = ROOT / "validation" / "logs" / f"cascades_burst_check_0134_{dt.date.today():%Y-%m-%d}.json"
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
