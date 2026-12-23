"""validation/exp_history_0134_1k.py -- order 0134, step 1k, the one read: three named leads on records no run had
read (Build 4o, approved by Cowork 2026-12-23, 12:04).

    python validation/exp_history_0134_1k.py [--manifest validation/logs/history_1k_manifest_2026-12-23.json]
                                             [--log <path>] [--draws 1000] [--boot 1000]

Per lead, on every testable row of its records (no learning part): the MH rate ratio with the manifest's bins, its
shared-offset block-permutation p, B's events in A's window, and the 25-year-block interval. A lead passes if p is
at most 0.05 / 3, at least 20 B events fall in the window, the ratio is at least 1.25 and the interval lies wholly
above 1. Lead 1 (eruption -> cold) must pass, or 1k is "not powered" and leads 2-3 are reported as read. Lead 1 is
also given per record and without Dobrovolny (beside, never lined). The log holds counts, ratios, intervals and p.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1j_rate as R  # noqa: E402
import history_1k_manifest as KM  # noqa: E402

__wiring__ = "STANDALONE"


def read(t, edges, draws: int, boot: int) -> dict:
    mask, x = t.state()
    obs = t.rr(mask, x, edges)
    offsets = R.draw_offsets(t.spans(), draws)
    null = []
    for k in offsets:
        mk, xk = t.state(k)
        null.append(t.rr(mk, xk, edges))
    st = t.strata(edges)
    ci = R.interval(st[mask], x[mask], t.y[mask], t.t[mask], t.m, boot) if mask.any() else None
    return {"rows": int(mask.sum()), "rows_in_window": int((x[mask] > 0).sum()),
            "events_in_window": int((t.y * x)[mask].sum()), "b_events": int(t.y[mask].sum()),
            "ratio": obs, "p": R.p_two_sided(obs, null), "interval": ci}


def passes(r: dict) -> bool:
    return bool(r["ratio"] is not None and r["interval"] is not None and r["p"] <= KM.P_LINE
                and r["events_in_window"] >= KM.MIN_EVENTS and r["ratio"] >= KM.RATIO and r["interval"][0] > 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default=str(ROOT / "validation" / "logs" / "history_1k_manifest_2026-12-23.json"))
    ap.add_argument("--log", default=str(ROOT / "validation" / "logs" /
                                         f"history_1k_read_{dt.date.today().isoformat()}.json"))
    ap.add_argument("--draws", type=int, default=R.DRAWS)
    ap.add_argument("--boot", type=int, default=R.BOOT)
    a = ap.parse_args()
    man = json.loads(pathlib.Path(a.manifest).read_text(encoding="utf-8"))
    cx = KM.Context1k(D.root())
    L = KM.leads(cx)
    res = {}
    for n, s in L.items():
        r = read(KM.build(cx, s, s["places"]), tuple(man["leads"][n]["bin_edges"]), a.draws, a.boot)
        r["pass"] = passes(r)
        res[n] = r
    lead1 = next(iter(L.values()))
    var = {}
    for v, ps in KM.variants(lead1["places"]).items():
        var[v] = read(KM.build(cx, lead1, ps), tuple(man["lead1_variants"][v]["bin_edges"]), a.draws, a.boot)
        var[v]["reaches_line"] = passes(var[v])
    first = next(iter(res))
    powered = res[first]["pass"]
    verdict = {n: ("passes" if r["pass"] else "killed") if powered else ("passes" if r["pass"] else "read only")
               for n, r in res.items()}
    out = {"order": "0134", "step": "1k", "date": dt.date.today().isoformat(),
           "manifest": pathlib.Path(a.manifest).name,
           "verdict": "control passes: leads 2-3 confirmed or killed" if powered else "not powered",
           "leads": res, "per_lead": verdict, "lead1_beside": var,
           "words": "a lead that passes is confirmed on records not read before"}
    pathlib.Path(a.log).write_text(json.dumps(out, indent=1), encoding="utf-8")
    for n, r in res.items():
        print(n, verdict[n], {k: r[k] for k in ("ratio", "p", "interval", "events_in_window", "rows")})
    for v, r in var.items():
        print("  lead1", v, {k: r[k] for k in ("ratio", "p", "interval", "events_in_window", "rows")})


if __name__ == "__main__":
    main()
