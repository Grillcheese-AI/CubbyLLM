"""validation/exp_history_0134_1j.py -- order 0134, step 1j, the one read: rare shocks by superposed epochs (Build
4n, approved by Cowork 2026-12-23, 11:43), on the tests the 1j manifest tried.

    python validation/exp_history_0134_1j.py [--manifest validation/logs/history_1j_manifest_2026-12-23.json]
                                             [--log <path>] [--draws 1000] [--boot 1000]

Per test: the MH rate ratio on the learning part and its block-permutation p (one shared offset per draw); BH at
q = 0.1 over the tried tests (the earthquake tests beside in their own family); on the scored part (later years
and held-out places) the ratio, B's events in A's window and the 25-year-block interval. A lead passes if it is
kept, has at least 20 B events in the window scored, a ratio of at least 1.25 (or at most 0.8) on the learned side,
and its 95% interval wholly on that side of 1. Eruption -> cold (short) must pass and at most 1 of the negative
controls (into eruption, into earthquakes) may, or no lead is reported as found. A pass is a "lead found on data
read before". The log holds counts, ratios and intervals only.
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

import exp_history_0134_1i as X1  # noqa: E402  (bh)
import history_1h_data as D  # noqa: E402
import history_1j_manifest as JM  # noqa: E402
import history_1j_rate as R  # noqa: E402
import history_1j_tests as T  # noqa: E402

__wiring__ = "STANDALONE"

UP, DOWN, MIN_EVENTS, Q = 1.25, 0.8, 20, 0.1


def learn_read(cx, name: str, rec: dict, offsets_cache: dict, draws: int) -> tuple[T.Test, dict]:
    pair, w = name.split("|")
    ka, kb = pair.split("->")
    t = T.Test(cx, ka, kb, T.WINDOWS[w], rec["cut"])
    edges = tuple(rec["bin_edges"])
    mask, x = t.state()
    obs = t.rr(t.learn & mask, x, edges)
    key = tuple(sorted(t.spans()))
    if key not in offsets_cache:
        offsets_cache[key] = R.draw_offsets(list(key), draws)
    null = []
    for k in offsets_cache[key]:
        mk, xk = t.state(k)
        null.append(t.rr(t.learn & mk, xk, edges))
    return t, {"learn_rr": obs, "p": R.p_two_sided(obs, null), "learn_events_in_window":
               int((t.y * x)[t.learn & mask].sum()), "learn_rows": int((t.learn & mask).sum())}


def scored_read(t: T.Test, rec: dict, out: dict, boot: int) -> None:
    edges = tuple(rec["bin_edges"])
    mask, x = t.state()
    sc = (~t.learn) & mask
    out["scored_rows"] = int(sc.sum())
    out["scored_rows_in_window"] = int((x[sc] > 0).sum())
    out["events_in_window"] = int((t.y * x)[sc].sum())
    out["scored_rr"] = t.rr(sc, x, edges)
    out["interval"] = (R.interval(t.strata(edges)[sc], x[sc], t.y[sc], t.t[sc], t.m, boot) if sc.any() else None)
    up = (out["learn_rr"] or 1.0) > 1
    r, ci = out["scored_rr"], out["interval"]
    out["side"] = "up" if up else "down"
    out["pass"] = bool(out["kept"] and out["events_in_window"] >= MIN_EVENTS and r is not None and ci is not None
                       and ((r >= UP and ci[0] > 1) if up else (r <= DOWN and ci[1] < 1)))


def family(cx, tests: dict, draws: int, boot: int) -> dict:
    cache, res, built = {}, {}, {}
    names = [n for n, v in tests.items() if v["tried"]]
    for n in names:
        built[n], res[n] = learn_read(cx, n, tests[n], cache, draws)
    kept = dict(zip(names, X1.bh([res[n]["p"] for n in names], Q))) if names else {}
    for n in names:
        res[n]["kept"] = kept[n]
        scored_read(built[n], tests[n], res[n], boot)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default=str(ROOT / "validation" / "logs" / "history_1j_manifest_2026-12-23.json"))
    ap.add_argument("--log", default=str(ROOT / "validation" / "logs" /
                                         f"history_1j_read_{dt.date.today().isoformat()}.json"))
    ap.add_argument("--draws", type=int, default=R.DRAWS)
    ap.add_argument("--boot", type=int, default=R.BOOT)
    a = ap.parse_args()
    man = json.loads(pathlib.Path(a.manifest).read_text(encoding="utf-8"))
    cx = T.Context(D.root(), json.loads(JM.MAN_1I.read_text(encoding="utf-8")))
    main_res = family(cx, man["tests"], a.draws, a.boot)
    quake_res = family(cx, man["beside_earthquakes"], a.draws, a.boot)
    pos = main_res.get("eruption->cold|short", {})
    neg_main = sorted(n for n, v in main_res.items() if n.split("|")[0].endswith("->eruption") and v["pass"])
    neg_quake = sorted(n for n, v in quake_res.items() if v["pass"])
    n_neg_tests = sum(1 for n in main_res if n.split("|")[0].endswith("->eruption")) + len(quake_res)
    leads = sorted(n for n, v in main_res.items() if v["pass"] and n != "eruption->cold|short"
                   and not n.split("|")[0].endswith("->eruption"))
    powered, clean = bool(pos.get("pass")), len(neg_main) + len(neg_quake) <= 1
    verdict = ("not powered" if not powered else "not clean" if not clean
               else "leads found on data read before" if leads else "kill: no lead shown")
    out = {"order": "0134", "step": "1j", "date": dt.date.today().isoformat(),
           "manifest": pathlib.Path(a.manifest).name, "verdict": verdict,
           "positive_control": {"test": "eruption->cold|short", "pass": powered, "record": pos},
           "negative_controls": {"tests": n_neg_tests, "passing_into_eruption": neg_main,
                                 "passing_into_earthquakes": neg_quake, "clean": clean},
           "tests_tried": len(main_res), "kept_bh": sum(v["kept"] for v in main_res.values()),
           "passing": sorted(n for n, v in main_res.items() if v["pass"]),
           "leads": leads if powered and clean else [], "leads_label": "leads found on data read before",
           "tests": main_res, "beside_earthquakes": quake_res}
    pathlib.Path(a.log).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("verdict", "tests_tried", "kept_bh", "passing", "leads")}, indent=1))
    print("positive:", {k: pos.get(k) for k in ("learn_rr", "p", "kept", "scored_rr", "interval", "events_in_window")})
    print("negative passing:", neg_main, neg_quake)


if __name__ == "__main__":
    main()
