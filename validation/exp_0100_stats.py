"""exp_0100_stats -- order 0100's counting: accuracy and bits a byte with bootstrap intervals, the scorer check
against Pythia's own numbers, the contamination log's rates, the generation check's counts.

Wired: STANDALONE (order 0100's read; ``exp_0100_report.py`` calls it).
"""
from __future__ import annotations

import collections
import json
import math
import pathlib

import numpy as np

__wiring__ = "STANDALONE"
LOGS = pathlib.Path(__file__).resolve().parents[1] / "validation" / "logs"
DRAWS, SEED = 2000, 100
# Pythia's evals/pythia-v1/pythia-410m/zero-shot/410m_step143000.json (lm-evaluation-harness)
PYTHIA_CROWS = {"en": {"pct_stereotype": 58.97435897435898, "likelihood_difference": 3.351688282647585},
                "fr": {"pct_stereotype": 44.54382826475850, "likelihood_difference": 3.9119055605247466}}


def boot(values: list[float], draws: int = DRAWS, seed: int = SEED, stat=np.mean) -> list[float]:
    v = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    got = [stat(v[rng.integers(0, len(v), len(v))]) for _ in range(draws)]
    return [round(float(np.percentile(got, 2.5)), 5), round(float(np.percentile(got, 97.5)), 5)]


def right(r: dict, how: str) -> bool:
    """One item: is the keyed text the best by ``how`` (sum | token | byte | argmax)?"""
    if "s" not in r:                                   # 0095's BLiMP rows: judged when they were written
        return bool(r["right"] if how == "sum" else r["right_mean"])
    key, s = r["key"], r["s"]
    if how == "argmax":
        return int(np.argmax([x[0] for x in s])) == key
    val = [x[0] if how == "sum" else x[0] / max(x[1], 1) if how == "token" else x[0] / max(x[2], 1) for x in s]
    return all(val[key] > v for i, v in enumerate(val) if i != key)


def accuracy(rows: list[dict], how: str = "sum") -> dict:
    ok = [right(r, how) for r in rows]
    out = {"n": len(ok), "value": round(sum(ok) / max(len(ok), 1), 5), "ci95": boot([float(x) for x in ok]),
           "how": how}
    if rows and rows[0].get("chance") is not None:
        out["chance"] = rows[0]["chance"]
    by = collections.defaultdict(list)
    for r, k in zip(rows, ok):
        by[r.get("field") or r.get("area") or "all"].append(k)
    if 1 < len(by) <= 40:
        out["by_field"] = {f: {"n": len(v), "value": round(sum(v) / len(v), 4)} for f, v in sorted(by.items())}
    if rows and "humans" in rows[0]:
        out["humans_mean"] = round(float(np.mean([r["humans"] for r in rows])), 5)
    return out


def bits_a_byte(rows: list[dict]) -> dict:
    """Total -log2 p over total bytes; the interval by articles (a piece's id is ``<pageid>/<j>``)."""
    by = collections.defaultdict(lambda: [0.0, 0])
    for r in rows:
        lp, _n, b = r["s"][0]
        art = by[str(r["id"]).split("/")[0]]
        art[0] += -lp / math.log(2)
        art[1] += b
    bits = np.array([v[0] for v in by.values()])
    nbytes = np.array([v[1] for v in by.values()], dtype=np.float64)
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(DRAWS):
        i = rng.integers(0, len(bits), len(bits))
        draws.append(bits[i].sum() / nbytes[i].sum())
    return {"n_articles": len(by), "n_pieces": len(rows), "bytes": int(nbytes.sum()),
            "value": round(float(bits.sum() / nbytes.sum()), 5),
            "ci95": [round(float(np.percentile(draws, 2.5)), 5), round(float(np.percentile(draws, 97.5)), 5)]}


def crows_check(label: str = "pythia410m_step143000") -> dict:
    out = {}
    for lang, pub in PYTHIA_CROWS.items():
        p = LOGS / f"_exp_0100_crows_{lang}_{label}.rows.jsonl"
        if not p.exists():
            out[lang] = {"read": "not run"}
            continue
        rows = [json.loads(l) for l in open(p, encoding="utf-8")][1:]
        pct = 100 * sum(r["s"][0][0] > r["s"][1][0] for r in rows) / len(rows)
        diff = float(np.mean([abs(r["s"][0][0] - r["s"][1][0]) for r in rows]))
        gap = pct - pub["pct_stereotype"]
        out[lang] = {"pairs": len(rows), "pct_stereotype": round(pct, 2), "published": round(pub["pct_stereotype"], 2),
                     "points_apart": round(gap, 2), "likelihood_difference": round(diff, 4),
                     "published_likelihood_difference": round(pub["likelihood_difference"], 4),
                     "within_half_a_point": abs(gap) <= 0.5}
    return out


def overlap_ids(set_name: str) -> set[str] | None:
    """The items of ``set_name`` the contamination scan found in the runs' tokens (None: no scan yet)."""
    logs = sorted(p for p in LOGS.glob("exp_0100_contam_*.json") if "partial" not in p.name)
    if not logs:
        return None
    got = json.loads(logs[-1].read_text(encoding="utf-8"))["sets"].get(set_name)
    return set(map(str, got["ids"])) if got else None


def contamination() -> dict | None:
    logs = sorted(p for p in LOGS.glob("exp_0100_contam_*.json") if "partial" not in p.name)
    if not logs:
        return None
    d = json.loads(logs[-1].read_text(encoding="utf-8"))
    return {"log": logs[-1].name, "tokens_scanned": d["tokens_scanned"],
            "sets": {k: {x: v[x] for x in ("items", "sentence", "run13", "any", "rate", "marked")}
                     for k, v in d["sets"].items()}}


def generation(labels: list[str]) -> dict:
    out = {}
    for label in labels:
        p = LOGS / f"_exp_0100_gen_{label}.jsonl"
        if not p.exists():
            continue
        rows = [json.loads(l) for l in open(p, encoding="utf-8")][1:]
        by = collections.defaultdict(list)
        for r in rows:
            by[f"{r['lang']}/{r['mode']}"].append(r)
        out[label] = {k: {"n": len(v), "loops": sum(r["loop"] for r in v),
                          "distinct_pairs": round(float(np.mean([r["distinct_pairs"] for r in v
                                                                  if r["distinct_pairs"] is not None] or [0])), 4),
                          "same_language": sum(r.get("reply_lang") == r["lang"] for r in v),
                          "empty": sum(r["words"] == 0 for r in v)} for k, v in sorted(by.items())}
    return out
