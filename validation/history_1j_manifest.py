"""validation/history_1j_manifest.py -- order 0134, step 1j: the run manifest, written and committed before the read
(Cowork, 2026-12-23, 11:43: "set the 3 bins of B's own past rate from the learning part only (its tertiles), and
write their edges into the 1j manifest").

    python validation/history_1j_manifest.py [--out validation/logs/history_1j_manifest_<date>.json]

It reads coverage and A's events, and B's events only in the learning part's own past (for the bins' edges). No
rate ratio, no B event in a window, and nothing of the scored part is read here. Holds:
- the splices per Mitchell table (segments, series after, spliced, refused, split);
- every test (ordered pair x window): its cut (1i's manifest), its testable rows in the learning part and in A's
  window there, tried or not by the floor (30 and 5), and the edges of its own-past bins;
- the earthquake tests beside (their own BH family), cut as in 1i's read;
- the line, the controls, the seeds.
"""
from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1j_rate as R  # noqa: E402
import history_1j_tests as T  # noqa: E402

__wiring__ = "STANDALONE"

KINDS = ("eruption", "cold", "war", "drought", "harvest", "price", "death", "disputes", "trade")
QUAKE_A = ("eruption", "cold", "war", "drought", "harvest", "price", "death", "trade")
FLOOR, FLOOR_IN = 30, 5
MAN_1I = ROOT / "validation" / "logs" / "history_1i_manifest_2026-12-23.json"


def entry(cx, ka, kb, lags, cut) -> dict:
    t = T.Test(cx, ka, kb, lags, cut)
    mask, x = t.state()
    sel = t.learn & mask
    n, n_in = int(sel.sum()), int((sel & (x > 0)).sum())
    ok = n >= FLOOR and n_in >= FLOOR_IN
    out = {"cut": cut, "learn_rows": n, "learn_rows_in_window": n_in, "scored_rows": int((~t.learn & mask).sum()),
           "tried": ok, "b_places": len(t.places), "a_places": len(t.aplaces)}
    if ok:
        out["bin_edges"] = list(t.edges(mask))
    else:
        out["why"] = f"under {FLOOR} testable learning rows or {FLOOR_IN} in the window"
    return out


def quake_cut(cx, ka) -> int:
    first = min(min(c) for _, c in cx.ev[ka].values() if c)
    if first < 1700:
        return 1800
    t = T.Test(cx, ka, "earthquake", (0,), 10 ** 6)
    ys = sorted(set((t.t + R.Y0).tolist()))
    return ys[int(0.6 * len(ys))] if ys else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"history_1j_manifest_{dt.date.today().isoformat()}.json"))
    a = ap.parse_args()
    man1i = json.loads(MAN_1I.read_text(encoding="utf-8"))
    cx = T.Context(D.root(), man1i)
    tests = {}
    for ka, kb in itertools.permutations(KINDS, 2):
        c = man1i["pairs"].get(f"{ka}->{kb}", {})
        for w, lags in T.WINDOWS.items():
            name = f"{ka}->{kb}|{w}"
            tests[name] = entry(cx, ka, kb, lags, c["cut"]) if "cut" in c else {"tried": False,
                                                                              "why": "no shared years (1i)"}
    beside = {}
    for ka in QUAKE_A:
        cut = quake_cut(cx, ka)
        for w, lags in T.WINDOWS.items():
            beside[f"{ka}->earthquake|{w}"] = entry(cx, ka, "earthquake", lags, cut)
    neg = [n for n in tests if n.split("|")[0].endswith("->eruption") and tests[n]["tried"]]
    out = {
        "order": "0134", "step": "1j", "date": dt.date.today().isoformat(), "manifest_1i": MAN_1I.name,
        "approved": "Cowork, 2026-12-23, 11:43 (Build 4n as written; bins from the learning part's tertiles)",
        "splices": cx.splices,
        "mitchell_series": {"pages": sum(v["segments"] for v in cx.splices.values()), "after": len(cx.series)},
        "floor": {"learn_rows": FLOOR, "in_window": FLOOR_IN, "counted_on": "coverage and A's events only"},
        "tests": tests, "tests_tried": sum(v["tried"] for v in tests.values()),
        "beside_earthquakes": beside, "beside_tried": sum(v["tried"] for v in beside.values()),
        "method": {"measure": "Mantel-Haenszel rate ratio; strata: B place x era x own-past bin",
                   "p": f"block permutation: one shared circular offset per draw, {R.DRAWS} draws, seed {R.SEED}, "
                        f"k from {R.MIN_K}-999, two-sided on log RR; BH q = 0.1 over the tried tests",
                   "interval": f"{R.BLOCK}-year blocks pooled over places, {R.BOOT} resamples, seed {R.SEED}",
                   "beside": "earthquakes: their own BH family, the same line"},
        "line": {"kept": "BH q = 0.1 on the learning part", "events_in_window_scored": 20,
                 "ratio": ">= 1.25 or <= 0.8 on the learned side", "interval": "95% wholly on that side of 1",
                 "beside_kinds_never_pass": True},
        "controls": {"positive": "eruption->cold|short must pass, else the read is 'not powered'",
                     "negative": {"into_eruption_tried": neg, "earthquakes_tried": sum(v["tried"] for v in beside.values()),
                                  "rule": "at most 1 of the negative-control tests may pass, else no lead is found"}},
        "label": "leads found on data read before",
    }
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"tests_tried": out["tests_tried"], "of": len(tests), "beside_tried": out["beside_tried"],
                      "into_eruption_tried": len(neg), "mitchell_series": out["mitchell_series"]}, indent=1))
    print("splices", json.dumps(cx.splices))
    print("positive control", tests["eruption->cold|short"])


if __name__ == "__main__":
    main()
