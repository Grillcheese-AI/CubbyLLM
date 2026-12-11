"""validation/exp_0113_they_seem.py -- order 0113: fit the fast ``They seem:`` reader, then read it against the trunk.

    python3 validation/exp_0113_they_seem.py fit [--quick]
    python3 validation/exp_0113_they_seem.py read [--n 1000] [--adapters talk_v3a:1,talk_curve_H:2] [--quick]
    python3 validation/exp_0113_they_seem.py fit --capped        (the Report's question 1)
    python3 validation/exp_0113_they_seem.py read --draw 2 [--reader DIR] [--adapters talk_curve_H:2] --tag NAME

``fit --capped``: neutral's rows cut to a share of the fit (none, a quarter, or a ninth as talk_curve_H's emotion rows
were in 0079), with the learning rate and length (up to 3,000 steps), all chosen on a held fifth of train, its comments
of one label and of several, by petal agreement scored as the read scores it; then refit on every single-label comment
with that cap, into ``$CUBBY_MODELS/tone_0113_capped/``. ``read --draw 2``: 1,000 test comments none of draw 1's.

``fit``: GoEmotions' train split, its single-label comments, the 28 labels as they come (not balanced: the read's prior
is the comments'), coded by ``tone_read.Codes``; the logistic regression's learning rate and length chosen on a fifth
of them (``exp_0112_tone.choose_logreg``), then refit on all and kept in ``$CUBBY_MODELS/tone_0113/``.

``read``: ``--n`` comments of GoEmotions' test split (its gold is multi-label), drawn once (seed 113), each read by
- the fast reader (``FastAppraiser``, in numpy and on the card, each from a cold ear cache, both timed a turn),
- the trunk (``ModelAppraiser`` on base450m_cont with each talk adapter named, on the card; ``:1`` / ``:2`` is the
  talk prompt's shape the adapter was trained on, ``CB_TALK_FORMAT``),
- no reader: the line says ``neutral``, the petal is calm (the lexical appraisal names no petal, so it is this floor).
Agreement: the read's petal is the petal of one of the gold labels; its first label is one of them.
Writes ``validation/logs/exp_0113_<step>_<date>.json``: numbers, labels and the comments' ids; no text.

Wired: STANDALONE (order 0113).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import random
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"


def _today() -> str:
    return datetime.date.today().isoformat()


CAPS = {"none": None, "quarter": 0.25, "ninth": 1 / 9}   # neutral's share of the fit rows; a ninth is H's (0079)
STEPS_CAPPED = (100, 300, 1000, 3000)                    # 0113's first fit ended on 1,000, the grid's end


def _capped(ix, y, neutral: int, share, seed: int):
    """``ix`` with neutral's rows cut to ``share`` of the rows kept (seeded); ``share`` None keeps all."""
    import numpy as np
    if share is None:
        return np.asarray(ix)
    neu, rest = [i for i in ix if y[i] == neutral], [i for i in ix if y[i] != neutral]
    k = min(len(neu), int(round(share / (1 - share) * len(rest))))
    return np.sort(np.array(rest + random.Random(seed).sample(neu, k)))


def choose_capped(X, y, held_X, held_gold, names, seed: int) -> dict:
    """The cap, learning rate and length with the best petal agreement on the held fifth of train, its comments of
    one label and of several alike (scored as the read scores: the petal of any gold label), the fit on the rest."""
    from exp_0112_tone import GRID_LR
    from cubbyllm.ops.grilly_readout import Readout
    neutral, rows = names.index("neutral"), []
    for cap, share in CAPS.items():
        ix = _capped(range(len(y)), y, neutral, share, seed)
        for lr in GRID_LR:
            r = Readout("logreg", len(names), lr=lr, steps=max(STEPS_CAPPED)).fit(X[ix], y[ix], checkpoints=STEPS_CAPPED)
            for s in STEPS_CAPPED:
                p = r.use(s).predict(held_X)
                sc = score([(names[j], _petal(names[j])) for j in p], held_gold)
                rows.append({"cap": cap, "lr": lr, "steps": s, "petal": sc["petal"], "label": sc["label"]})
        print(cap, max((x for x in rows if x["cap"] == cap), key=lambda x: (x["petal"], x["label"])), flush=True)
    best = max(rows, key=lambda x: (x["petal"], x["label"]))
    return {"best": best, "grid": rows}


def _petal(label: str):
    from cubbyllm.affect.mood import LABEL_PETAL
    return LABEL_PETAL[label]


def fit_capped(a) -> dict:
    """Question 1 of 0113's Report: neutral capped as H's rows were, the cap and length chosen on the held fifth."""
    import numpy as np
    from tone_data_0112 import _ge
    from cubbyllm.affect.tone_read import Codes, model_dir, save
    from cubbyllm.ops.grilly_readout import Readout
    rows, names = _ge("train")
    perm = np.random.default_rng(a.seed).permutation(len(rows))
    held = [rows[i] for i in perm[:len(rows) // 5]]
    one = [rows[i] for i in perm[len(rows) // 5:] if len(rows[i]["labels"]) == 1]
    allone = [r for r in rows if len(r["labels"]) == 1]
    if a.quick:                                         # a smoke run: small slices, its own folder
        held, one, allone = held[:600], one[:3000], allone[:3000]
    codes, t0 = Codes(), time.perf_counter()
    X, y = codes.rows([r["text"] for r in one]), np.array([r["labels"][0] for r in one])
    hX, hg = codes.rows([r["text"] for r in held]), [[names[j] for j in r["labels"]] for r in held]
    print(f"coded {len(y)} + {len(held)} comments in {time.perf_counter() - t0:.0f}s", flush=True)
    ch = choose_capped(X, y, hX, hg, names, a.seed)
    b_ = ch["best"]
    XA, yA = codes.rows([r["text"] for r in allone]), np.array([r["labels"][0] for r in allone])
    ix = _capped(range(len(yA)), yA, names.index("neutral"), CAPS[b_["cap"]], a.seed)
    t0 = time.perf_counter()
    W, b = Readout("logreg", len(names), lr=b_["lr"], steps=b_["steps"]).fit(XA[ix], yA[ix]).weights()
    fitted = {"split": "train", "single_label": True, "n_fit": int(len(ix)), "cap": b_["cap"], "lr": b_["lr"],
              "steps": b_["steps"], "held_petal": b_["petal"], "held_label": b_["label"], "held_n": len(held),
              "seed": a.seed, "date": _today(), "fit_seconds": round(time.perf_counter() - t0, 1),
              "counts": np.bincount(yA[ix], minlength=len(names)).tolist()}
    save(model_dir() + "_capped" + ("_quick" if a.quick else ""), W, b, names, codes.version(), **fitted)
    print(f"reader -> tone_0113_capped: {b_}", flush=True)
    return {**fitted, "grid": ch["grid"]}


def fit(a) -> dict:
    import numpy as np
    from exp_0112_tone import choose_logreg
    from tone_data_0112 import _ge
    from cubbyllm.affect.tone_read import Codes, model_dir, save
    from cubbyllm.ops.grilly_readout import Readout
    if a.capped:
        return fit_capped(a)
    rows, names = _ge("train")
    one = [r for r in rows if len(r["labels"]) == 1]
    if a.quick:
        one = random.Random(a.seed).sample(one, 3000)
    codes, t0 = Codes(), time.perf_counter()
    X, y = codes.rows([r["text"] for r in one]), np.array([r["labels"][0] for r in one])
    print(f"coded {len(y)} comments in {time.perf_counter() - t0:.0f}s", flush=True)
    lr, steps, val = choose_logreg(X, y, len(names), a.seed)
    t0 = time.perf_counter()
    W, b = Readout("logreg", len(names), lr=lr, steps=steps).fit(X, y).weights()
    out = model_dir() + ("_quick" if a.quick else "")
    fitted = {"split": "train", "single_label": True, "n_fit": int(len(y)), "lr": lr, "steps": steps,
              "val_accuracy": val, "seed": a.seed, "date": _today(), "fit_seconds": round(time.perf_counter() - t0, 1),
              "counts": np.bincount(y, minlength=len(names)).tolist()}
    save(out, W, b, names, codes.version(), **fitted)
    print(f"reader -> {os.path.basename(out)}: lr {lr}, {steps} steps, accuracy on the held fifth {val}", flush=True)
    return fitted


def score(reads: list, gold: list) -> dict:
    """``reads`` [(label, petal)], ``gold`` [[labels]] -> agreement overall and by the gold first label's petal."""
    from cubbyllm.affect.mood import LABEL_PETAL
    from cubbyllm.affect.perception import PETALS
    pok = [p is not None and p in {LABEL_PETAL[g] for g in G} for (_, p), G in zip(reads, gold)]
    lok = [lab in G for (lab, _), G in zip(reads, gold)]
    by = {}
    for P in PETALS:
        ix = [i for i, G in enumerate(gold) if LABEL_PETAL[G[0]] == P]
        if ix:
            by[P] = {"n": len(ix), "petal": round(sum(pok[i] for i in ix) / len(ix), 4),
                     "label": round(sum(lok[i] for i in ix) / len(ix), 4)}
    n = max(1, len(gold))
    return {"petal": round(sum(pok) / n, 4), "label": round(sum(lok) / n, 4),
            "named_a_petal": round(sum(p is not None for _, p in reads) / n, 4),
            "label_in_goemotions": round(sum(lab in LABEL_PETAL for lab, _ in reads) / n, 4), "by_petal": by}


def _ms(xs: list) -> dict:
    import numpy as np
    x = np.asarray(xs, float)
    return {"mean": round(float(x.mean()), 3), "median": round(float(np.median(x)), 3),
            "p95": round(float(np.percentile(x, 95)), 3), "max": round(float(x.max()), 3)}


def _same(r1: list, r2: list) -> dict:
    n = max(1, len(r1))
    return {"petal": round(sum(a[1] == b[1] for a, b in zip(r1, r2)) / n, 4),
            "label": round(sum(a[0] == b[0] for a, b in zip(r1, r2)) / n, 4)}


def read(a) -> dict:
    from tone_data_0112 import _ge
    from cubbyllm.affect.mood import LABEL_PETAL
    from cubbyllm.affect.tone_read import Codes, FastAppraiser, model_dir
    rows, names = _ge("test")
    pick = sorted(random.Random(113).sample(range(len(rows)), a.n if a.draw == 1 else 1000))
    if a.draw == 2:                                     # 1,000 others: none of the first read's comments
        first = set(pick)
        pick = sorted(random.Random(1132).sample([i for i in range(len(rows)) if i not in first], a.n))
    texts, gold = [rows[i]["text"] for i in pick], [[names[j] for j in rows[i]["labels"]] for i in pick]
    path = a.reader or model_dir() + ("_quick" if a.quick else "")
    res = {"order": "0113", "date": _today(), "n": a.n, "seed": 113 if a.draw == 1 else 1132, "draw": a.draw,
           "reader": os.path.basename(path), "ids": [rows[i]["id"] for i in pick],
           "gold_first_petal_counts": {}, "reads": {}, "times_ms": {}, "per_comment": {}}
    for G in gold:
        p = LABEL_PETAL[G[0]]
        res["gold_first_petal_counts"][p] = res["gold_first_petal_counts"].get(p, 0) + 1
    shared = Codes()
    for backend in ("numpy", "card"):                   # each from a cold ear cache (its own Ear), the table shared
        fa = FastAppraiser(path=path, codes=Codes(shared.enc), backend=backend)
        out, ms = [], []
        for t in texts:
            r = fa.read(t, "en")
            out.append((r["label"], r["petal"]))
            ms.append(r["ms"])
        res["reads"][f"fast_{backend}"], res["times_ms"][f"fast_{backend}"] = score(out, gold), _ms(ms)
        res["per_comment"][f"fast_{backend}"] = [lab for lab, _ in out]
        res["reader_fit"] = fa.meta["fit"]
        print(backend, res["reads"][f"fast_{backend}"]["petal"], res["times_ms"][f"fast_{backend}"], flush=True)
    floor = [("neutral", "calm")] * len(texts)
    res["reads"]["no_reader"] = score(floor, gold)
    fast = [(lab, LABEL_PETAL[lab]) for lab in res["per_comment"]["fast_numpy"]]
    res["fast_numpy_vs_card_same_label"] = _same(fast, [(lab, None) for lab in res["per_comment"]["fast_card"]])["label"]
    if a.adapters:
        res.update(trunk(a, texts, gold, fast))
    return res


def trunk(a, texts: list, gold: list, fast: list) -> dict:
    from cubbyllm.affect.mood import LABEL_PETAL
    from cubbyllm.affect.perception import ModelAppraiser
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.emit.talk import Cubby450mTalk
    from cubbyllm.local_paths import expand
    m = expand("$CUBBY_MODELS")
    specs = [s.split(":") for s in a.adapters.split(",")]
    tr = Cubby450mTrunk(f"{m}/base450m_cont/grilly", f"{m}/base450m_cont/grilly/tokenizer.json",
                        {name: f"{m}/base450m_cont/{name}" for name, _ in specs})
    out = {"reads_trunk": {}, "times_ms_trunk": {}, "fast_vs_trunk": {}, "trunk_formats": dict(specs)}
    for name, fmt in specs:
        os.environ["CB_TALK_FORMAT"] = fmt
        ap = ModelAppraiser(Cubby450mTalk(tr, role=name))
        ap.read("hello there", "en")                     # the first call loads the base and swaps the adapter in
        reads, ms = [], []
        for i, t in enumerate(texts):
            t0 = time.perf_counter()
            r = ap.read(t, "en")
            ms.append(1000 * (time.perf_counter() - t0))
            reads.append((r.get("label"), r.get("petal")))
            if (i + 1) % 100 == 0:
                print(name, i + 1, round(sum(ms) / len(ms)), "ms a read", flush=True)
        out["reads_trunk"][name], out["times_ms_trunk"][name] = score(reads, gold), _ms(ms)
        out["fast_vs_trunk"][name] = _same(fast, reads)
        out.setdefault("per_comment_trunk", {})[name] = [lab if lab in LABEL_PETAL else ("(other)" if lab else None)
                                                         for lab, _ in reads]
        print(name, out["reads_trunk"][name]["petal"], out["times_ms_trunk"][name], flush=True)
    return out


def lines(res: dict, served: str | None) -> dict:
    fast, t = res["reads"]["fast_numpy"]["petal"], res["times_ms"]
    out = {"fast_petal": fast, "fast_ms_mean": {k: t[k]["mean"] for k in t}, "time": min(v["mean"] for v in t.values()) <= 5.0}
    for name, r in (res.get("reads_trunk") or {}).items():
        out[f"petal_vs_{name}"] = {"trunk": r["petal"], "difference": round(fast - r["petal"], 4),
                                   "met": fast >= r["petal"] - 0.02, "served": name == served}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("fit", "read"))
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--adapters", default="talk_v3a:1,talk_curve_H:2", help="name:format,...; empty: no trunk read")
    ap.add_argument("--served", default="talk_v3a", help="the talk adapter served today (the line's)")
    ap.add_argument("--reader", default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--capped", action="store_true", help="fit: neutral capped, the cap chosen on the held fifth")
    ap.add_argument("--draw", type=int, default=1, choices=(1, 2), help="read: 2 = 1,000 comments none of draw 1's")
    ap.add_argument("--tag", default="", help="a suffix for the log's name")
    a = ap.parse_args()
    if a.quick and a.step == "read":
        a.n = min(a.n, 40)
    res = fit(a) if a.step == "fit" else read(a)
    tag = ("_quick" if a.quick else "") + ("_capped" if a.capped else "") + (f"_{a.tag}" if a.tag else "")
    if a.step == "read":
        res["lines"] = lines(res, a.served)
        print(json.dumps(res["lines"], indent=1))
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / f"exp_0113_{a.step}_{_today()}{tag}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
