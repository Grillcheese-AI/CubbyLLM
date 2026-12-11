"""validation/exp_0126_form_keys.py -- order 0126: refusals with no program keyed by supervised form probes.

    CUBBY_DATA=<data root> python3 validation/exp_0126_form_keys.py --planted <0122's run dir>

Probes: one per Mintaka type, one against the rest, on 0123's stored states (mean pooling, standardised, C 0.01), fit on
Mintaka train's six dev categories (0123's split) without 0122's 1,200 planted questions; each type's threshold lets
through 1% of the other types on the two gate categories (books, politics), the planted questions left out there too.
The keys (``selfimprove.forms.FormKeys``) are read on 0124's turns: the filtered set's gate split (the line), the
unfiltered set, and all 10,492 background refusals. Logs numbers only (``validation/logs/exp_0126_<date>.json``).

Wired: STANDALONE (order 0126).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import pathlib
import re
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
TYPES3 = ("comparative", "superlative", "count")
C = 0.01
FPR = 0.01
FORM = re.compile(r"\bhow many\b|\bnumber of\b|\bmost\b|\bleast\b|\bmore\b|\bless\b|\bfewer\b|\b\w+est\b|\b\w+er than\b"
                  r"|\bfirst\b|\blast\b", re.I)                 # 0124's form rule, the same words


def states_for(ids: list[str]) -> np.ndarray:
    """0123's stored states (mean pooling) for these ids, in their order."""
    from cubbyllm.local_paths import data_dir
    at, M = {}, []
    for f in sorted(pathlib.Path(data_dir("probe_0123")).glob("chunk_*.npz")):
        z = np.load(f)
        for i, x in zip(z["ids"], z["mean"]):
            at[str(i)] = len(M)
            M.append(x)
    missing = [i for i in ids if i not in at]
    if missing:
        sys.exit(f"{len(missing)} turns have no state in probe_0123")
    return np.stack([M[at[i]] for i in ids]).astype(np.float32)


def thresholds(S: np.ndarray, labels: list[str], types: list[str], fpr: float = FPR) -> dict:
    """Each type's threshold: the score that lets ``fpr`` of the other types' rows through."""
    lab = np.array(labels)
    return {t: float(np.quantile(S[lab != t, j], 1 - fpr)) for j, t in enumerate(types)}


def line(keys: list[str], types: list) -> dict:
    """Each planted type: the share of its turns keyed as it, and the purity of that key."""
    out = {}
    for t in TYPES3:
        k = f"form:{t}"
        mine = [kk for kk, ty in zip(keys, types) if ty == t]
        keyed = [ty for kk, ty in zip(keys, types) if kk == k]
        share = sum(kk == k for kk in mine) / max(1, len(mine))
        purity = sum(ty == t for ty in keyed) / max(1, len(keyed))
        out[t] = {"refused": len(mine), "share": round(share, 4), "purity": round(purity, 4), "key_size": len(keyed),
                  "found": share >= 0.7 and purity >= 0.8}
    return out


def main() -> None:
    import exp_0122_gap_groups as E22
    import exp_0123_state_probe as E23
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from cubbyllm.selfimprove.forms import FormKeys
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--planted", required=True)
    a = ap.parse_args()
    planted = {x.strip() for x in open(os.path.join(a.planted, "ids.txt"), encoding="utf-8") if x.strip()}
    rows23 = E23.load_rows()
    mi = [i for i, r in enumerate(rows23) if r["type"] is not None and r["id"] not in planted]
    X23 = states_for([rows23[i]["id"] for i in mi])
    labels, cats = [rows23[i]["type"] for i in mi], [rows23[i]["cat"] for i in mi]
    gc = E23.gate_cats([r["cat"] for r in rows23 if r["type"] is not None])
    tr = np.array([c not in gc for c in cats])
    types = sorted(set(labels))
    sc = StandardScaler().fit(X23[tr])
    probes = [LogisticRegression(C=C, max_iter=3000).fit(sc.transform(X23[tr]), (np.array(labels)[tr] == t).astype(int))
              for t in types]

    def score(X):
        Z = sc.transform(X)
        return np.stack([p.decision_function(Z) for p in probes], axis=1)

    th = thresholds(score(X23[~tr]), list(np.array(labels)[~tr]), types)
    fk = FormKeys(types, score, th)
    rows, counts = E22.load(a.planted)
    order = np.random.default_rng(122).permutation(len(rows))
    rows = [dict(rows[i], split=E22.split_of(rows[i]["id"])) for i in order]
    X = states_for([r["id"] for r in rows])
    t0 = time.perf_counter()
    keys = fk.key_of(X)
    ms = 1000 * (time.perf_counter() - t0) / len(rows)
    res = {"order": "0126", "date": datetime.date.today().isoformat(), "gate_categories": gc, "types": types,
           "trained_on": int(tr.sum()), "calibrated_on": int((~tr).sum()), "planted_left_out": len(planted),
           "thresholds": {t: round(v, 4) for t, v in th.items()}, "probe_ms_a_turn": round(ms, 4)}
    filt = [i for i, r in enumerate(rows) if r["type"] or not FORM.search(r["q"])]
    gate_f = [i for i in filt if rows[i]["split"] == "gate"]
    res["gate_filtered"] = line([keys[i] for i in gate_f], [rows[i]["type"] for i in gate_f])
    found = {t: res["gate_filtered"][t]["found"] for t in TYPES3}
    res["lines"] = {"found": found, "met": all(found.values()), "kill": not all(found.values())}
    gate_u = [i for i, r in enumerate(rows) if r["split"] == "gate"]
    res["gate_unfiltered"] = line([keys[i] for i in gate_u], [rows[i]["type"] for i in gate_u])
    cnt = [i for i in gate_u if keys[i] == "form:count" and not rows[i]["type"]]
    res["gate_unfiltered"]["count_key_background"] = {"turns": len(cnt), "with_count_words":
                                                      sum(bool(E23.COUNT_WORDS.search(rows[i]["q"])) for i in cnt)}
    bg = [i for i, r in enumerate(rows) if not r["type"]]
    fk.keys.update(keys[i] for i in bg)
    kc = collections.Counter(keys[i] for i in bg)
    res["background"] = {"turns": len(bg), "keys": dict(kc.most_common()),
                         "none_share": round(kc["form:none"] / len(bg), 4),
                         "candidates_20": sorted(fk.failures(min_size=20))}
    print(json.dumps({k: res[k] for k in ("thresholds", "gate_filtered", "lines", "gate_unfiltered", "background")},
                     indent=1), flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / f"exp_0126_{res['date']}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
