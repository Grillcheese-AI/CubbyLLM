"""validation/exp_history_0134_1l.py -- order 0134, step 1l: continuous measures, the last of the series (Build 4p,
approved by Cowork 2026-12-23, 12:25).

    python validation/exp_history_0134_1l.py --manifest-only   # writes validation/logs/history_1l_manifest_<date>.json
    python validation/exp_history_0134_1l.py                   # the one read: history_1l_read_<date>.json

The manifest reads no anomaly and no window mean: key years kept and skipped, each record's places, years and sd,
the leads' markets and rows (in A's window and outside). The read: the control's composite anomaly (years 0-2
against -5..-1, sd units), its p over 10,000 pseudo-eruption offsets (two-sided) and its 25-year-block interval;
beside, each record in native units and years 3-5; leads 2 and 3's row-weighted gap, p (10,000 shared offsets on A,
two-sided) and interval. Every record here was read before in 0/1 form: a check of the method, not a discovery.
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
import history_1l_epochs as EP  # noqa: E402
import history_1l_prices as PR  # noqa: E402

__wiring__ = "STANDALONE"

DRAWS, LINE_P = 10_000, 0.05
LOGS = ROOT / "validation" / "logs"


def setup(base):
    recs = EP.records(base)
    raw, span = EP.eruption_years(base)
    cx = KM.Context1k(base)
    b, left = PR.changes(base)
    L = KM.leads(cx)
    leads = {"lead2: drought->price change|short": PR.Lead(cx.a_places("drought"), b, L["lead2: drought->price|short"]["places"],
                                                           L["lead2: drought->price|short"]["src"], (0, 1, 2)),
             "lead3: war->price change|long": PR.Lead(cx.a_places("war"), b, L["lead3: war->price|long"]["places"],
                                                      L["lead3: war->price|long"]["src"], tuple(range(3, 11)))}
    return recs, raw, span, leads, left


def manifest(base, out: pathlib.Path) -> None:
    recs, raw, span, leads, left = setup(base)
    kept = {h: EP.keep(v) for h, v in raw.items()}
    rec_info = {}
    for r, places in recs.items():
        rec_info[r] = {p: {"hemisphere": h, "years": len(s), "first": min(s), "last": max(s),
                           "sd": EP.Place(s, False).sd} for p, (h, s) in places.items() if s}
    lead_info = {}
    for n, ld in leads.items():
        mask, x = ld.state()
        lead_info[n] = ld.counts(mask, x)
    m = {"order": "0134", "step": "1l", "date": dt.date.today().isoformat(),
         "approved": "Cowork, 2026-12-23, 12:25 (Build 4p; leads 2-3 with 25-year-block intervals)",
         "eruption_span": list(span),
         "key_years": {h: {"eruptions": len(raw[h]), "kept": len(kept[h]), "skipped": len(raw[h]) - len(kept[h])}
                       for h in raw},
         "records": rec_info, "leads": lead_info, "allen_unger_left_out": left,
         "line": {"control": "composite anomaly (years 0-2, sd units) < 0, p <= 0.05 (two-sided, 10,000 pseudo-"
                             "eruption offsets), 25-year-block 95% interval wholly below 0; a fail stops the series",
                  "leads": "p <= 0.05 (two-sided, 10,000 shared offsets on A) and the interval wholly on one side of "
                           "0: a 'lead on data read before', with its side; never a finding"},
         "read_before": "every record here was read in 0/1 form in 1h-1k"}
    out.write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(json.dumps({"key_years": m["key_years"], "leads": lead_info,
                      "places": {r: len(v) for r, v in rec_info.items()}}, indent=1))


def control(recs, raw, span, scale: bool, lags=(0, 2), draws: int = DRAWS, null: bool = True) -> dict:
    built = EP.build(recs, scale)
    keys, a = EP.stat(built, raw, span, None, lags)
    obs = float(a.mean()) if len(a) else None
    out = {"key_years_used": int(len(a)), "mean_anomaly": obs, "interval": EP.block_interval(keys, a)}
    if null and obs is not None:
        nv = []
        for k in EP.offsets(span, draws):
            _, an = EP.stat(built, raw, span, k, lags)
            if len(an):
                nv.append(float(an.mean()))
        out["p"] = EP.p_two_sided(obs, nv)
    return out


def lead_read(ld: PR.Lead, draws: int = DRAWS) -> dict:
    mask, x = ld.state()
    obs = ld.gap(mask, x)
    nv = []
    for k in R.draw_offsets(ld.spans(), draws):
        mk, xk = ld.state(k)
        g = ld.gap(mk, xk)
        if g is not None:
            nv.append(g)
    p = EP.p_two_sided(obs, nv) if obs is not None else 1.0
    ci = ld.interval(mask, x)
    side = None if obs is None else ("up" if obs > 0 else "down")
    lead = bool(obs is not None and ci is not None and p <= LINE_P and (ci[0] > 0 or ci[1] < 0))
    return {**ld.counts(mask, x), "gap": obs, "p": p, "interval": ci, "side": side, "lead_on_data_read_before": lead}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest-only", action="store_true")
    a = ap.parse_args()
    today = dt.date.today().isoformat()
    base = D.root()
    if a.manifest_only:
        manifest(base, LOGS / f"history_1l_manifest_{today}.json")
        return
    recs, raw, span, leads, _ = setup(base)
    ctl = control(recs, raw, span, True)
    ctl["pass"] = bool(ctl["mean_anomaly"] is not None and ctl["mean_anomaly"] < 0 and ctl.get("p", 1) <= LINE_P
                       and ctl["interval"] is not None and ctl["interval"][1] < 0)
    beside = {"years 3-5 (sd units)": control(recs, raw, span, True, (3, 5), null=False)}
    for r in recs:
        beside[f"{r} alone (native units)"] = control({r: recs[r]}, raw, span, False, null=False)
    res = {n: lead_read(ld) for n, ld in leads.items()}
    out = {"order": "0134", "step": "1l", "date": today, "manifest": f"history_1l_manifest_{today}.json",
           "verdict": "the continuous method has the power" if ctl["pass"] else "not powered: the series stops",
           "control": ctl, "control_beside": beside, "leads": res,
           "words": "records read before in 0/1 form: a check of the method, not a discovery"}
    (LOGS / f"history_1l_read_{today}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"verdict": out["verdict"], "control": ctl}, indent=1))
    for n, r in beside.items():
        print(" ", n, r)
    for n, r in res.items():
        print(n, r)


if __name__ == "__main__":
    main()
