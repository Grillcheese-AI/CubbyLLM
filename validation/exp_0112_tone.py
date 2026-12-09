"""validation/exp_0112_tone.py -- order 0112's read: tone and registers by trained readouts over Cubby's own codes.

    python3 validation/exp_0112_tone.py --cache <a token cache with _holdout.json> --tokenizer <tokenizer.json> [--quick]

Inputs (one row a text, unit-normed): ``wi`` the served word codes with their IDF weight, averaged over the text's words;
``e`` the ear's codes averaged over its sentences; ``wie`` both side by side; ``bank`` 0111's bank not learning, read on
the card over ``wi``'s words. Readouts (``cubbyllm/ops/grilly_readout.py``, on the card): ``mean``, ``ear``, ``logreg``
(its learning rate and length chosen on a fifth of the fit rows, then refit on all of them). Tasks
(``tone_data_0112``): ``emotion`` (GoEmotions, Ekman's 7), ``sentiment4`` / ``sentiment8`` (Topical-Chat), ``registers``.

Writes ``validation/logs/exp_0112_tone_<date>.json``: numbers only, no text.

Wired: STANDALONE (order 0112).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import random
import re
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
INPUTS = ("wi", "e", "wie", "bank")
GRID_LR, GRID_STEPS = (1.0, 4.0, 16.0, 64.0), (100, 300, 1000)
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")


class Features:
    def __init__(self) -> None:
        import numpy as np
        from cubbyllm.affect.ear import Ear
        from cubbyllm.ops.grilly_register import GrillyBank
        from cubbyllm.snn.afferent import words
        from cubbyllm.snn.register_bank import RegisterBank
        from cubbyllm.worlds.fact_pool import V4_TABLE
        from cubbyllm.worlds.fast_words import FastWordEncoder
        self.np, self.words, self.ear = np, words, Ear()
        self.enc = FastWordEncoder.from_npz(str(V4_TABLE))
        self.d = self.enc.k * self.enc.l
        self.scale = 1.0 / max(max(self.enc._idf.values(), default=1.0), self.enc.default_idf)
        self.bank = GrillyBank(RegisterBank(self.d, seed=0, norm=False))
        self.seconds = {k: 0.0 for k in INPUTS}

    def _unit(self, v):
        return v / (self.np.linalg.norm(v) + 1e-8)

    def rows(self, texts: list) -> dict:
        np = self.np
        out = {k: [] for k in ("wi", "e", "bank")}
        for t in texts:
            t0 = time.perf_counter()
            ws = self.words(t)
            W = (np.stack([self.enc.encode(w).reshape(-1) for w in ws]) * np.float32(self.scale) if ws
                 else np.zeros((1, self.d), np.float32))
            wi = self._unit(W.mean(0))
            t1 = time.perf_counter()
            ss = [s for s in _SENT.split(t) if s.strip()] or [t]
            e = self._unit(np.mean([self.ear.code(s) for s in ss], 0))
            if len(self.ear._codes) > 50_000:
                self.ear._codes.clear()
            t2 = time.perf_counter()
            bank = self._unit(self.bank.read(W, learn=False).mean(0) + 1e-9)
            t3 = time.perf_counter()
            self.seconds["wi"] += t1 - t0
            self.seconds["e"] += t2 - t1
            self.seconds["bank"] += t3 - t2
            out["wi"].append(wi)
            out["e"].append(e)
            out["bank"].append(bank)
        return {k: np.stack(v).astype(np.float32) for k, v in out.items()}

    def view(self, F: dict, inp: str):
        """``wie`` is built when it is read (both halves side by side), so it is never stored."""
        return (self.np.concatenate([F["wi"], F["e"]], 1) / self.np.sqrt(2.0)).astype(self.np.float32) \
            if inp == "wie" else F[inp]


def choose_logreg(X, y, C, seed: int) -> tuple[float, int, float]:
    """The learning rate and length with the best accuracy on a fifth of the fit rows (held from fitting)."""
    import numpy as np
    from cubbyllm.ops.grilly_readout import Readout, accuracy
    idx = np.random.default_rng(seed).permutation(len(y))
    val, tr = idx[:len(y) // 5], idx[len(y) // 5:]
    best = (-1.0, GRID_LR[0], GRID_STEPS[0])
    for lr in GRID_LR:
        r = Readout("logreg", C, lr=lr, steps=max(GRID_STEPS)).fit(X[tr], y[tr], checkpoints=GRID_STEPS)
        for s in GRID_STEPS:
            a = accuracy(r.use(s).predict(X[val]), y[val])
            if a > best[0]:
                best = (a, lr, s)
    return best[1], best[2], round(best[0], 4)


def read_task(name, task, feats, seed) -> dict:
    import numpy as np
    from cubbyllm.ops.grilly_readout import METHODS, Readout, accuracy, confusion, per_class
    C = len(task["names"])
    yf, yt = np.asarray(task["fit"][1]), np.asarray(task["test"][1])
    Ff, Ft = feats.rows(task["fit"][0]), feats.rows(task["test"][0])
    res = {"classes": task["names"], "n_fit": int(len(yf)), "n_test": int(len(yt)),
           "fit_counts": np.bincount(yf, minlength=C).tolist(), "test_counts": np.bincount(yt, minlength=C).tolist(),
           "majority": round(float(np.bincount(yt, minlength=C).max() / max(1, len(yt))), 4)}   # the floor to beat
    for inp in INPUTS:
        res[inp] = {}
        Xf, Xt = feats.view(Ff, inp), feats.view(Ft, inp)
        for m in METHODS:
            kw = {}
            if m == "logreg":
                lr, steps, val = choose_logreg(Xf, yf, C, seed)
                kw, res[inp]["logreg_chosen"] = {"lr": lr, "steps": steps}, {"lr": lr, "steps": steps, "val": val}
            r = Readout(m, C, **kw).fit(Xf, yf)
            t0 = time.perf_counter()
            pred = r.predict(Xt)
            ms = 1000 * (time.perf_counter() - t0) / max(1, len(yt))
            pc = per_class(pred, yt, C)
            res[inp][m] = {"accuracy": round(accuracy(pred, yt), 4),
                           "macro_recall": round(float(np.mean([x for x in pc if x is not None])), 4),
                           "per_class": pc, "confusion": confusion(pred, yt, C), "readout_ms_a_text": round(ms, 4)}
        print(name, inp, {m: res[inp][m]["accuracy"] for m in METHODS}, flush=True)
    return res


def lines(r: dict) -> dict:
    from cubbyllm.ops.grilly_readout import METHODS
    best = lambda task, inps=("wi", "e", "wie", "bank"): max(r[task][i][m]["accuracy"] for i in inps for m in METHODS)  # noqa: E731
    top_m = lambda task: max(METHODS, key=lambda m: r[task]["wi"][m]["accuracy"])  # noqa: E731
    compact = all(abs(r[t]["bank"][top_m(t)]["accuracy"] - r[t]["wi"][top_m(t)]["accuracy"]) <= 0.03
                  for t in ("emotion", "registers"))
    cost = max(r[t][i][m]["readout_ms_a_text"] for t in ("emotion", "registers") for i in INPUTS for m in METHODS)
    return {"emotion_best": best("emotion"), "emotion": best("emotion") >= 0.55,
            "registers_best": best("registers"), "registers": best("registers") >= 0.90,
            "compact": compact, "cost_ms_max": cost, "cost": cost <= 2.0, "kill": best("emotion") < 0.50}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    from tone_data_0112 import emotion, registers, sentiment
    feats = Features()
    sent = sentiment(a.seed, *((60, 30, 1000) if a.quick else (1000, 300, 10000)))
    tasks = {"emotion": emotion(a.seed, cap=60 if a.quick else None), "sentiment4": sent["four"],
             "sentiment8": sent["eight"],
             "registers": registers(a.cache, a.tokenizer, a.seed, *((20, 10, 10) if a.quick else (100, 50, 50)))}
    keep = 400 if a.quick else 5000                     # sentiment8's test: a seeded sample, its labels as they come
    idx = random.Random(a.seed + 3).sample(range(len(tasks["sentiment8"]["test"][1])),
                                           min(keep, len(tasks["sentiment8"]["test"][1])))
    tasks["sentiment8"]["test"] = tuple([x[i] for i in idx] for x in tasks["sentiment8"]["test"])
    if a.quick:
        tasks["emotion"]["test"] = tuple(x[:140] for x in tasks["emotion"]["test"])
    out = {"order": "0112", "date": datetime.date.today().isoformat(), "quick": a.quick, "seed": a.seed,
           "grid": {"lr": GRID_LR, "steps": GRID_STEPS}}
    for name, task in tasks.items():
        out[name] = read_task(name, task, feats, a.seed)
    n_texts = sum(out[t]["n_fit"] + out[t]["n_test"] for t in tasks)
    out["codes_ms_a_text"] = {k: round(1000 * v / max(1, n_texts), 3) for k, v in feats.seconds.items()}
    out["lines"] = lines(out)
    print("lines", json.dumps(out["lines"]), "codes ms", out["codes_ms_a_text"], flush=True)
    name = f"exp_0112_tone_{out['date']}{'_quick' if a.quick else ''}.json"
    (ROOT / "validation" / "logs" / name).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", name)


if __name__ == "__main__":
    main()
