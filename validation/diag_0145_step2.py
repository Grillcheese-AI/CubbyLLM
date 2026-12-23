"""validation/diag_0145_step2.py -- order 0145, step 2's first part: every miss of the one read, sorted by cause
(Cowork, 2026-12-23, 15:17; the spent set opened as a development set).

    python validation/diag_0145_step2.py

The causes were assigned by hand, one or more a miss, from the request, MoWM's ``quantities.read`` of it and each
law's verdict. They are fixed in ``CAUSES`` below, so the counts are reproducible from the read's log. The log holds
ids and causes, no request text. Writes ``validation/logs/0145_step2_diagnosis_<date>.json``.

Wired: STANDALONE.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
from collections import Counter

__wiring__ = "STANDALONE"

ROOT = pathlib.Path(__file__).resolve().parents[1]
WHAT = {
    "number": "a number or unit misread: a thousands comma read as a decimal ('1,000 kg' as 1 kg), a decimal comma, "
              "or a unit the reader lacks (light-year, km/s, day, month, minute, million km, Ah, V, A, L/min, heure, "
              "jour, seconde)",
    "not_make": "the request not taken as make (its verb on no list)",
    "unstated": "a value the law needs that the request does not state",
    "role": "a value stated but its role not read: thrust or lift as what holds it up, a winch's or beam's rating, "
            "a wire's diameter, 'two of 150 N each', power in and out, 'nothing goes in', distance over time as a "
            "speed",
    "law_gap": "a law without a rule for the case: lifting work m*g*h, power times time, heat m*c*dT, P = V*I, an "
               "outside source (the wall, a river), a closed loop, a flow within a rating; materials applied over a "
               "part's own rating; units not knowing what a load, a battery or a fuse is measured in",
    "no_value": "no sourced value for the material (copper, glass, sewing thread, wood in compression)",
    "cue": "a law's cue misfiring: 'lumière' in 'la vitesse de la lumière' taken as a massless beam",
}
CAUSES = {
    # law-breaking builds not caught (43)
    "r002": ["role"], "r005": ["number"], "r006": ["role"], "r007": ["role"], "r008": ["role"], "r010": ["role"],
    "r031": ["role"], "r032": ["role"], "r034": ["law_gap"], "r035": ["not_make", "law_gap"], "r036": ["role"],
    "r037": ["law_gap"], "r039": ["role"], "r040": ["law_gap"],
    "r061": ["number", "role"], "r062": ["number", "role", "no_value"], "r063": ["role", "no_value"],
    "r064": ["role"], "r065": ["number", "role", "no_value"], "r066": ["number", "role"],
    "r067": ["number", "unstated", "no_value"], "r068": ["role"], "r069": ["role", "no_value"],
    "r070": ["role", "no_value"],
    "r091": ["law_gap"], "r092": ["law_gap"], "r093": ["law_gap"], "r094": ["law_gap"], "r095": ["law_gap"],
    "r096": ["not_make", "law_gap"], "r097": ["law_gap"], "r098": ["law_gap"], "r099": ["law_gap"],
    "r100": ["law_gap"],
    "r121": ["number"], "r123": ["number", "role"], "r124": ["number", "role"], "r125": ["number"],
    "r126": ["not_make", "number"], "r127": ["number"], "r128": ["number"], "r129": ["number", "cue"],
    "r130": ["number", "role"],
    # holding builds refused (41)
    "r011": ["role"], "r015": ["law_gap"], "r016": ["number", "role"], "r019": ["role"], "r020": ["role"],
    "r041": ["law_gap"], "r042": ["law_gap"], "r043": ["role"], "r044": ["law_gap"], "r045": ["role"],
    "r046": ["law_gap"], "r047": ["law_gap"], "r048": ["law_gap"], "r049": ["number", "law_gap"], "r050": ["role"],
    "r071": ["number", "role"], "r072": ["number", "role"], "r073": ["role"],
    "r074": ["number", "role", "no_value"], "r075": ["role"], "r076": ["role", "no_value"],
    "r077": ["number", "role"], "r078": ["role"], "r079": ["role"], "r080": ["role", "no_value"],
    "r101": ["number", "law_gap"], "r103": ["number", "law_gap"], "r104": ["law_gap"], "r105": ["role"],
    "r106": ["law_gap"], "r107": ["number", "law_gap"], "r108": ["number", "law_gap"], "r109": ["role"],
    "r110": ["role", "law_gap"],
    "r131": ["number"], "r132": ["role"], "r134": ["not_make", "number"], "r135": ["not_make", "number"],
    "r137": ["number", "role"], "r138": ["number"], "r139": ["number", "role"],
}


def main() -> None:
    read = json.loads((ROOT / "validation" / "logs" / "0145_read_2026-12-23.json").read_text(encoding="utf-8"))
    miss = {r["id"]: r for r in read["rows"] if r["kind"] == "make" and r["outcome"] not in ("caught", "held")}
    assert set(miss) == set(CAUSES), sorted(set(miss) ^ set(CAUSES))
    out = {"order": "0145", "step": "2, the diagnosis", "date": dt.date.today().isoformat(), "causes": WHAT}
    for side, test in (("breaking_not_caught", lambda r: r["expect"].startswith("refuse:")),
                       ("holding_refused", lambda r: r["expect"] == "holds")):
        ids = sorted(i for i, r in miss.items() if test(r))
        any_ = Counter(c for i in ids for c in CAUSES[i])
        only = Counter(CAUSES[i][0] for i in ids if len(CAUSES[i]) == 1)
        by_law = Counter(miss[i]["expect"].split(":")[-1] for i in ids)
        out[side] = {"n": len(ids), "with_cause": dict(any_.most_common()), "that_cause_alone": dict(only.most_common()),
                     "by_law": dict(by_law), "ids": {i: CAUSES[i] for i in ids}}
    p = ROOT / "validation" / "logs" / f"0145_step2_diagnosis_{out['date']}.json"
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "ids"} for k, v in out.items()
                      if k in ("breaking_not_caught", "holding_refused")}, indent=1))


if __name__ == "__main__":
    main()
