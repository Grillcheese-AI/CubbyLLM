"""validation/exp_0122_gap_groups.py -- order 0122: refused turns grouped by their words, against planted types.

    CUBBY_DATA=<data root> python3 validation/exp_0122_gap_groups.py --planted <dir of run_c's mintaka0122 records>

Turns: every turn 0054's arm C refused on SimpleQA, NQ, WebQ and AA (``<data>/system_eval/run_0054/c_<bench>.jsonl``),
the background; and the Mintaka comparative, superlative and count questions the same stack refused
(``<planted>/c_grilly2_mintaka0122.jsonl``), planted. Each turn is dev or gate by its id's hash; the stream is the
turns in a seeded order. The grid (threshold, margin, window) is read on dev, the chosen rule once on gate, and the
background with its words shuffled across turns (lengths kept) is the noise control. Grouping is across refusal codes
(the order's amendment). Logs numbers and ids only (``validation/logs/exp_0122_<date>.json``); the groups'
descriptions, words included, go off the repo (``<data>/selfimprove/groups_0122_<date>.json``).

Wired: STANDALONE (order 0122).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import itertools
import json
import os
import pathlib
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
TYPES = ("comparative", "superlative", "count")
GRID = {"threshold": (0.20, 0.25, 0.30, 0.35), "margin": (0.0, 0.02), "window": (2000, 5000)}
BACKGROUND = ("simpleqa", "nq", "webq", "aa")


def _today() -> str:
    return datetime.date.today().isoformat()


def split_of(tid: str) -> str:
    return "dev" if int(hashlib.sha1(tid.encode()).hexdigest(), 16) % 2 == 0 else "gate"


def load(planted_dir: str) -> tuple[list[dict], dict]:
    from cubbyllm.local_paths import data_dir
    from system_eval.bench import load as bench_load
    rows, counts = [], {"background": {}, "planted": {}}
    for b in BACKGROUND:
        n = 0
        for line in open(data_dir("system_eval", "run_0054", f"c_{b}.jsonl"), encoding="utf-8"):
            r = json.loads(line)
            if r.get("verdict") == "refused" and r.get("question"):
                rows.append({"id": r["id"], "q": r["question"], "code": r.get("refusal") or "", "type": None})
                n += 1
        counts["background"][b] = n
    types = {r["id"]: r["meta"]["type"] for r in bench_load("mintaka0122")}
    ids = {x.strip() for x in open(os.path.join(planted_dir, "ids.txt"), encoding="utf-8") if x.strip()}
    seen = collections.Counter()
    for line in open(os.path.join(planted_dir, "c_grilly2_mintaka0122.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["id"] not in ids:
            continue
        seen[(types[r["id"]], r.get("verdict"))] += 1
        if r.get("verdict") == "refused":
            rows.append({"id": r["id"], "q": r["question"], "code": r.get("refusal") or "", "type": types[r["id"]]})
    counts["planted"] = {f"{t}/{v}": n for (t, v), n in sorted(seen.items())}
    return rows, counts


def run(rows: list[dict], X: np.ndarray, rule) -> object:
    from cubbyllm.selfimprove.groups import Grouper
    g = Grouper(rule)
    for r, x in zip(rows, X):
        g.add(r["id"], x, "")                           # across codes (the amendment)
    return g


def score(groups: list[dict], rows: list[dict]) -> dict:
    """Each planted type's best group (share of its refused turns, purity), and the groups with no planted majority."""
    tp = {r["id"]: r["type"] for r in rows}
    n_t = collections.Counter(r["type"] for r in rows if r["type"])
    out = {"types": {}, "groups": len(groups)}
    for t in TYPES:
        best = {"share": 0.0, "purity": 0.0, "size": 0}
        for g in groups:
            k = sum(1 for m in g["members"] if tp.get(m) == t)
            purity = k / len(g["members"])
            share = k / max(1, n_t[t])
            if purity >= 0.8 and share > best["share"]:
                best = {"share": round(share, 4), "purity": round(purity, 4), "size": len(g["members"])}
        out["types"][t] = {"refused": n_t[t], **best, "found": best["share"] >= 0.7}
    out["unplanted"] = sum(1 for g in groups
                           if max(collections.Counter(tp.get(m) for m in g["members"]).values()) / len(g["members"])
                           < 0.5 or all(tp.get(m) is None for m in g["members"]))
    out["mean_share"] = round(float(np.mean([out["types"][t]["share"] for t in TYPES])), 4)
    return out


def shuffled(rows: list[dict], words, seed: int) -> list[str]:
    """The background's turns with their words drawn from all background words (each turn keeps its length)."""
    bag = [w for r in rows if r["type"] is None for w in words(r["q"])]
    rng = np.random.default_rng(seed)
    rng.shuffle(bag)
    out, i = [], 0
    for r in rows:
        if r["type"] is None:
            n = len(words(r["q"]))
            out.append(" ".join(bag[i:i + n]))
            i += n
    return out


def main() -> None:
    from cubbyllm.local_paths import data_dir
    from cubbyllm.selfimprove.groups import Rule, describe, unit
    from cubbyllm.selfimprove.signature import of
    from cubbyllm.snn.afferent import words
    from cubbyllm.worlds.fact_pool import V4_TABLE
    from cubbyllm.worlds.fast_words import FastWordEncoder
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--planted", required=True)
    ap.add_argument("--seed", type=int, default=122)
    a = ap.parse_args()
    rows, counts = load(a.planted)
    order = np.random.default_rng(a.seed).permutation(len(rows))
    rows = [rows[i] for i in order]
    enc = FastWordEncoder.from_npz(str(V4_TABLE))
    t0 = time.perf_counter()
    X = np.stack([unit(enc.encode(r["q"]).reshape(-1)) for r in rows])
    ms = round(1000 * (time.perf_counter() - t0) / len(rows), 3)
    res = {"order": "0122", "date": _today(), "seed": a.seed, "counts": counts, "encode_ms_a_turn": ms, "dev": [],
           "signature_view": {}}
    planted = [r for r in rows if r["type"]]
    res["signature_view"] = {"codes": dict(collections.Counter(r["code"] for r in planted)),
                             "signature_keys": len({of("", "en", task="wd").key() for _ in planted})}
    split = {s: [i for i, r in enumerate(rows) if split_of(r["id"]) == s] for s in ("dev", "gate")}
    dev_rows, dev_X = [rows[i] for i in split["dev"]], X[split["dev"]]
    for th, mg, wd in itertools.product(GRID["threshold"], GRID["margin"], GRID["window"]):
        rule = Rule(threshold=th, margin=mg, min_size=20, window=wd)
        t0 = time.perf_counter()
        sc = score(run(dev_rows, dev_X, rule).groups(), dev_rows)
        res["dev"].append({"threshold": th, "margin": mg, "window": wd, **sc, "seconds": round(time.perf_counter() - t0, 1)})
        print("dev", th, mg, wd, sc["mean_share"], {t: sc["types"][t]["share"] for t in TYPES}, sc["groups"], flush=True)
    best = max(res["dev"], key=lambda d: (d["mean_share"], d["threshold"]))
    rule = Rule(threshold=best["threshold"], margin=best["margin"], min_size=20, window=best["window"])
    res["chosen"] = {k: best[k] for k in ("threshold", "margin", "window")}
    gate_rows, gate_X = [rows[i] for i in split["gate"]], X[split["gate"]]
    g = run(gate_rows, gate_X, rule)
    G = g.groups()
    res["gate"] = score(G, gate_rows)
    res["gate"]["lapsed"] = g.lapsed
    sh = shuffled(gate_rows, words, a.seed)
    Xs = np.stack([unit(enc.encode(q).reshape(-1)) for q in sh])
    gs = run([{"id": f"s{i}"} for i in range(len(sh))], Xs, rule)
    res["control"] = {"shuffled_groups": len(gs.groups()), "real_unplanted_groups": res["gate"]["unplanted"],
                      "kill": len(gs.groups()) >= 0.5 * max(1, res["gate"]["unplanted"])}
    res["lines"] = {"found": {t: res["gate"]["types"][t]["found"] for t in TYPES},
                    "kill": (not all(res["gate"]["types"][t]["found"] for t in TYPES)) or res["control"]["kill"]}
    texts = {r["id"]: r["q"] for r in gate_rows}
    df = collections.Counter()
    for r in gate_rows:
        df.update(set(words(r["q"])))
    tp = {r["id"]: (r["type"], r["code"]) for r in gate_rows}
    desc = [{"key": x["key"], "size": len(x["members"]), "words": describe(x["members"], texts, words, df, len(gate_rows)),
             "codes": dict(collections.Counter(tp[m][1] for m in x["members"])),
             "types": dict(collections.Counter(tp[m][0] or "background" for m in x["members"]))} for x in G]
    res["gate"]["group_sizes"] = [d["size"] for d in desc]
    out = data_dir("selfimprove")
    os.makedirs(out, exist_ok=True)
    json.dump(desc, open(os.path.join(out, f"groups_0122_{_today()}.json"), "w", encoding="utf-8"), indent=1,
              ensure_ascii=False)
    print(json.dumps({"chosen": res["chosen"], "gate": res["gate"]["types"], "control": res["control"],
                      "lines": res["lines"]}, indent=1), flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / f"exp_0122_{_today()}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
