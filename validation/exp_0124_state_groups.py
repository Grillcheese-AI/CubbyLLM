"""validation/exp_0124_state_groups.py -- order 0124: 0122's grouping again, on the programs seat's state (0123's).

    CUBBY_DATA=<data root> python3 validation/exp_0124_state_groups.py --planted <0122's run dir>

The turns are 0122's (``exp_0122_gap_groups.load``: 0054's refusals and the 1,200 refused Mintaka questions, in 0122's
seeded order and dev / gate split). Each turn's vector is 0123's stored state (mean pooling, ``<data>/probe_0123``),
centred by the dev turns' mean or standardised on them, then unit length. Primary read: the background without the
planted forms (``FORM``, a broad word rule). Grid on dev, the gate once, 0122's line. Noise control: the gate's
filtered background grouped on its real states and with each dimension permuted across turns. Baseline: the word codes,
0122's grid, the same filtered set. Secondary: the unfiltered set on the state. Logs numbers only
(``validation/logs/exp_0124_<date>.json``); the groups' members and codes go off the repo.

Wired: STANDALONE (order 0124).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import itertools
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
FORM = re.compile(r"\bhow many\b|\bnumber of\b|\bmost\b|\bleast\b|\bmore\b|\bless\b|\bfewer\b|\b\w+est\b|\b\w+er than\b"
                  r"|\bfirst\b|\blast\b", re.I)
COUNT_WORDS = re.compile(r"\bhow many\b|\bnumber of\b", re.I)
GRID = {"prep": ("centre", "standardise"), "threshold": (0.3, 0.4, 0.5, 0.6, 0.7), "margin": (0.0, 0.02),
        "window": (2000, 5000)}
WORD_GRID = {"threshold": (0.20, 0.25, 0.30, 0.35), "margin": (0.0, 0.02), "window": (2000, 5000)}
SEED = 124


def filtered(rows: list[dict]) -> list[dict]:
    """Every planted turn, and the background turns the form rule does not match."""
    return [r for r in rows if r["type"] or not FORM.search(r["q"])]


def prep(X: np.ndarray, dev: np.ndarray, how: str) -> np.ndarray:
    """Centred (or standardised) by the dev rows, then each row unit length."""
    mu = X[dev].mean(0)
    Y = X - mu
    if how == "standardise":
        Y = Y / (X[dev].std(0) + 1e-6)
    n = np.linalg.norm(Y, axis=1, keepdims=True)
    return (Y / np.where(n > 0, n, 1)).astype(np.float32)


def permuted(X: np.ndarray, seed: int = SEED) -> np.ndarray:
    """Each column permuted across rows on its own: every value's distribution kept, the rows' structure broken."""
    rng = np.random.default_rng(seed)
    return np.stack([X[rng.permutation(len(X)), j] for j in range(X.shape[1])], axis=1)


def states_for(ids: list[str]) -> np.ndarray:
    from cubbyllm.local_paths import data_dir
    d = pathlib.Path(data_dir("probe_0123"))
    files = sorted(d.glob("chunk_*.npz"))
    at, M = {}, []
    for f in files:
        z = np.load(f)
        for i, x in zip(z["ids"], z["mean"]):
            at[str(i)] = len(M)
            M.append(x)
    missing = [i for i in ids if i not in at]
    if missing:
        sys.exit(f"{len(missing)} turns have no state in probe_0123")
    return np.stack([M[at[i]] for i in ids]).astype(np.float32)


def grid_read(rows, X, grid, run, score) -> tuple[dict, list]:
    """The grid on dev; the chosen rule (0122's: the best mean share, ties to the higher threshold)."""
    from cubbyllm.selfimprove.groups import Rule
    dev = np.array([r["split"] == "dev" for r in rows])
    out = []
    preps = grid.get("prep", (None,))
    for p in preps:
        Y = X if p is None else prep(X, dev, p)
        dr, dX = [r for r, k in zip(rows, dev) if k], Y[dev]
        for th, mg, wd in itertools.product(grid["threshold"], grid["margin"], grid["window"]):
            t0 = time.perf_counter()
            sc = score(run(dr, dX, Rule(threshold=th, margin=mg, min_size=20, window=wd)).groups(), dr)
            out.append({"prep": p, "threshold": th, "margin": mg, "window": wd, **sc,
                        "seconds": round(time.perf_counter() - t0, 1)})
            print("dev", p, th, mg, wd, sc["mean_share"], {t: sc["types"][t]["share"] for t in sc["types"]},
                  sc["groups"], flush=True)
    best = max(out, key=lambda d: (d["mean_share"], d["threshold"]))
    return best, out


def gate_read(rows, X, best, run, score) -> tuple[dict, object, list, np.ndarray]:
    from cubbyllm.selfimprove.groups import Rule
    dev = np.array([r["split"] == "dev" for r in rows])
    Y = X if best["prep"] is None else prep(X, dev, best["prep"])
    gr, gX = [r for r, k in zip(rows, dev) if not k], Y[~dev]
    g = run(gr, gX, Rule(threshold=best["threshold"], margin=best["margin"], min_size=20, window=best["window"]))
    sc = score(g.groups(), gr)
    sc["lapsed"] = g.lapsed
    return sc, g, gr, gX


def main() -> None:
    import exp_0122_gap_groups as E
    from cubbyllm.local_paths import data_dir
    from cubbyllm.selfimprove.groups import Rule, unit
    from cubbyllm.worlds.fact_pool import V4_TABLE
    from cubbyllm.worlds.fast_words import FastWordEncoder
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--planted", required=True)
    a = ap.parse_args()
    rows, counts = E.load(a.planted)
    order = np.random.default_rng(122).permutation(len(rows))         # 0122's order
    rows = [dict(rows[i], split=E.split_of(rows[i]["id"])) for i in order]
    X_all = states_for([r["id"] for r in rows])
    keep = [i for i, r in enumerate(rows) if r["type"] or not FORM.search(r["q"])]
    F, XF = [rows[i] for i in keep], X_all[keep]
    res = {"order": "0124", "date": datetime.date.today().isoformat(), "counts": counts,
           "filtered": {"background_kept": sum(1 for r in F if not r["type"]),
                        "background_removed": sum(1 for r in rows if not r["type"]) - sum(1 for r in F if not r["type"]),
                        "planted": sum(1 for r in F if r["type"])}}
    best, dev = grid_read(F, XF, GRID, E.run, E.score)
    res["dev_state"] = dev
    res["chosen"] = {k: best[k] for k in ("prep", "threshold", "margin", "window")}
    sc, g, gr, gX = gate_read(F, XF, best, E.run, E.score)
    res["gate_state"] = sc
    bgi = [i for i, r in enumerate(gr) if not r["type"]]
    rule = Rule(threshold=best["threshold"], margin=best["margin"], min_size=20, window=best["window"])
    real = len(E.run([gr[i] for i in bgi], gX[bgi], rule).groups())
    perm = len(E.run([gr[i] for i in bgi], np.stack([unit(v) for v in permuted(gX[bgi])]), rule).groups())
    res["control"] = {"real_background_groups": real, "permuted_groups": perm, "kill": perm >= 0.5 * max(1, real)}
    found = {t: sc["types"][t]["found"] for t in sc["types"]}
    res["lines"] = {"found": found, "met": all(found.values()) and not res["control"]["kill"],
                    "kill": (not all(found.values())) or res["control"]["kill"]}
    print(json.dumps({"chosen": res["chosen"], "gate": sc["types"], "control": res["control"], "lines": res["lines"]},
                     indent=1), flush=True)
    tp = {r["id"]: (r["type"], r["code"]) for r in gr}
    desc = [{"key": x["key"], "size": len(x["members"]), "codes": dict(collections.Counter(tp[m][1] for m in x["members"])),
             "types": dict(collections.Counter(tp[m][0] or "background" for m in x["members"]))} for x in g.groups()]
    res["gate_state"]["group_sizes"] = [d["size"] for d in desc]
    res["gate_state"]["group_types"] = [d["types"] for d in desc]
    out = data_dir("selfimprove")
    os.makedirs(out, exist_ok=True)
    json.dump(desc, open(os.path.join(out, f"groups_0124_{res['date']}.json"), "w", encoding="utf-8"), indent=1)
    sec = {k: best[k] for k in ("prep", "threshold", "margin", "window")}
    usc, ug, ugr, _ = gate_read(rows, X_all, sec, E.run, E.score)
    utype, texts = {r["id"]: r["type"] for r in ugr}, {r["id"]: r["q"] for r in ugr}
    cgroups = [x for x in ug.groups() if any(utype.get(m) == "count" for m in x["members"])]
    if cgroups:                                     # count's best group on the unfiltered set: its background's words
        cb = max(cgroups, key=lambda x: sum(utype.get(m) == "count" for m in x["members"]))
        bgm = [m for m in cb["members"] if not utype.get(m)]
        usc["count_best_group"] = {"size": len(cb["members"]), "background": len(bgm),
                                   "background_with_count_words": sum(bool(COUNT_WORDS.search(texts[m])) for m in bgm)}
    res["gate_state_unfiltered"] = usc
    enc = FastWordEncoder.from_npz(str(V4_TABLE))
    W = np.stack([unit(enc.encode(r["q"]).reshape(-1)) for r in F])
    wbest, wdev = grid_read(F, W, WORD_GRID, E.run, E.score)
    res["dev_words"] = wdev
    res["gate_words"], *_ = gate_read(F, W, wbest, E.run, E.score)
    res["chosen_words"] = {k: wbest[k] for k in ("threshold", "margin", "window")}
    print(json.dumps({"words": res["gate_words"]["types"], "unfiltered": usc["types"],
                      "count_best_group": usc.get("count_best_group")}, indent=1), flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / f"exp_0124_{res['date']}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
