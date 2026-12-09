"""validation/exp_0111_register.py -- order 0111's read: the register bank against its controls, on the CPU.

    <grilly2's python> validation/exp_0111_register.py --cache <a token cache with _holdout.json>
        --tokenizer <tokenizer.json> [--backend grilly|numpy] [--inputs w,e] [--quick] [--threads 4]

Registers: seven sources' held-out tails and two kinds of people's lines (``register_data_0111``), each split into
the stream the bank learns from, the readout's fit and the test. Tone: GoEmotions' single-label comments in Ekman's
groups (fit and test only; the bank learns from the register stream alone). Inputs: ``w`` the served word codes (one
step a word, each unit-normed as 0097's W), ``wi`` the same codes keeping the served encoder's IDF weight (scaled
by the largest; the banks do not normalise them), ``e`` the ear's sentence codes (one step a sentence). Arms: ``raw`` (the mean input code), ``bank_fixed``,
``bank``, ``spiking``, ``kmeans``. Readout: nearest class mean, cosine. Retention: a fresh bank learns four registers,
the readout is fit, it learns the other five, and the first four's test documents are read again. ``--backend grilly``
(the default) runs every bank on the card (``cubbyllm/ops/grilly_register.py``, grilly2); ``numpy`` on the CPU.

Writes ``validation/logs/exp_0111_register_<date>.json``: numbers only, no text.

Wired: STANDALONE (order 0111).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
FIRST = ("arxiv", "nemotron_legal", "nemotron_code", "topical_chat")   # learned first in the retention read
ARMS = ("raw", "bank_fixed", "bank", "spiking", "kmeans")
LEARNS = ("bank", "spiking", "kmeans")
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")


class Inputs:
    def __init__(self, kind: str) -> None:
        import numpy as np
        self.np, self.kind, self._cache = np, kind, {}
        self.norm = kind != "wi"
        if kind in ("w", "wi"):
            from cubbyllm.snn.afferent import words
            from cubbyllm.worlds.fact_pool import V4_TABLE
            from cubbyllm.worlds.fast_words import FastWordEncoder
            self.enc, self.words = FastWordEncoder.from_npz(str(V4_TABLE)), words
            self.d = self.enc.k * self.enc.l
            self.scale = 1.0 / max(max(self.enc._idf.values(), default=1.0), self.enc.default_idf)
        else:
            from cubbyllm.affect.ear import Ear
            self.ear = Ear()
            self.d = self.ear.dim

    def codes(self, text: str):
        np = self.np
        if self.kind in ("w", "wi"):                      # on the fly: a word's code is a table lookup
            ws = self.words(text)
            if not ws:
                return np.zeros((0, self.d), np.float32)
            X = np.stack([self.enc.encode(w).reshape(-1) for w in ws])
            return X if self.kind == "w" else X * np.float32(self.scale)
        X = self._cache.get(text)                         # the ear's codes are kept (float16): a sentence costs ~1 ms
        if X is None:
            ss = [s for s in _SENT.split(text) if s.strip()]
            X = np.stack([self.ear.code(s) for s in ss]).astype(np.float16) if ss else np.zeros((0, self.d), np.float16)
            self._cache[text] = X
            if len(self.ear._codes) > 50_000:             # the ear's own feature cache, kept small
                self.ear._codes.clear()
        return X.astype(np.float32)


BACKEND = "grilly"
LR = 0.02          # the banks' learning rate (the module's default); ``--lr`` for the exploratory read


def make(arm: str, inp, seed: int):
    if BACKEND == "grilly" and arm != "raw":
        from cubbyllm.ops.grilly_register import GrillyBank
        return GrillyBank(_make(arm, inp, seed))
    return _make(arm, inp, seed)


def _make(arm: str, inp, seed: int):
    from cubbyllm.snn.register_bank import KMeansBank, RegisterBank
    d, nm = inp.d, inp.norm
    return {"raw": lambda: None, "bank_fixed": lambda: RegisterBank(d, seed=seed, norm=nm),
            "bank": lambda: RegisterBank(d, lr=LR, seed=seed, norm=nm),
            "spiking": lambda: RegisterBank(d, lr=LR, seed=seed, spiking=True, norm=nm),
            "kmeans": lambda: KMeansBank(d, lr=LR, seed=seed, norm=nm)}[arm]()


def rep(inp, bank, X):
    from cubbyllm.snn.register_bank import represent, unit_rows
    if bank is None:
        if not len(X):
            return unit_rows(X.sum(0) + 1e-6)
        return unit_rows((unit_rows(X) if inp.norm else X).mean(0))
    return unit_rows(represent(bank.read(X, learn=False)) + 1e-9)


def readout(inp, bank, fit: dict) -> dict:
    import numpy as np
    from cubbyllm.snn.register_bank import unit_rows
    return {c: unit_rows(np.mean([rep(inp, bank, inp.codes(t)) for t in ts], 0)) for c, ts in fit.items()}


def accuracy(inp, bank, means: dict, test: dict, reps: list | None = None) -> tuple[float, list]:
    labels = list(means)
    out, right = [], 0
    for c, ts in test.items():
        for t in ts:
            r = rep(inp, bank, inp.codes(t))
            out.append(r)
            right += max(labels, key=lambda lab: float(r @ means[lab])) == c
    return right / max(1, len(out)), out


def stream_through(inp, bank, docs: list, learn: bool) -> float:
    t0 = time.perf_counter()
    for t in docs:
        bank.read(inp.codes(t), learn=learn)
    return time.perf_counter() - t0


def run_arm(arm, inp, reg, tone, order, seed) -> dict:
    import numpy as np
    bank = make(arm, inp, seed)
    res = {}
    if bank is not None:
        if arm == "spiking":
            res["spike_share"] = bank.calibrate([inp.codes(t) for t in order[:20]], target=0.06)
            res["gain"] = bank.gain
        res["stream_s"] = round(stream_through(inp, bank, order, learn=arm in LEARNS), 1)
        res["health"] = bank.health()
    t0 = time.perf_counter()
    means = readout(inp, bank, {c: s["fit"] for c, s in reg.items()})
    acc, _ = accuracy(inp, bank, means, {c: s["test"] for c, s in reg.items()})
    steps = sum(len(inp.codes(t)) for s in reg.values() for t in s["fit"] + s["test"])
    res["read_ms_a_step"] = round(1000 * (time.perf_counter() - t0) / max(1, steps), 3)
    res["registers"] = round(acc, 4)
    tmeans = readout(inp, bank, {g: f for g, (f, _) in tone.items()})
    res["tone"] = round(accuracy(inp, bank, tmeans, {g: t for g, (_, t) in tone.items()})[0], 4)
    res["dims"] = int(inp.d if bank is None else bank.n)
    return res


def retention(arm, inp, reg, seed, rng) -> dict:
    import numpy as np
    bank = make(arm, inp, seed)
    first, second = [c for c in reg if c in FIRST], [c for c in reg if c not in FIRST]
    a = [t for c in first for t in reg[c]["stream"]]
    b = [t for c in second for t in reg[c]["stream"]]
    rng.shuffle(a)
    rng.shuffle(b)
    if arm == "spiking":
        bank.calibrate([inp.codes(t) for t in a[:20]], target=0.06)
    stream_through(inp, bank, a, learn=True)
    fit, test = {c: reg[c]["fit"] for c in first}, {c: reg[c]["test"] for c in first}
    means = readout(inp, bank, fit)
    before, r0 = accuracy(inp, bank, means, test)
    stream_through(inp, bank, b, learn=True)
    after_old, r1 = accuracy(inp, bank, means, test)
    after_refit, _ = accuracy(inp, bank, readout(inp, bank, fit), test)
    drift = float(np.mean([float(x @ y) for x, y in zip(r0, r1)]))
    return {"first": first, "before": round(before, 4), "after_old_readout": round(after_old, 4),
            "after_refit": round(after_refit, 4), "drop": round(before - after_old, 4), "cosine_to_before": round(drift, 4)}


def lines(r: dict) -> dict:
    bank, fixed, raw, sp = r["bank"], r["bank_fixed"], r["raw"], r["spiking"]
    ret = r.get("retention", {}).get("bank", {})
    return {"learning_matters": bank["registers"] - fixed["registers"] >= 0.05,
            "nothing_lost": raw["registers"] - bank["registers"] <= 0.03,
            "keeps": ret.get("drop", 1.0) <= 0.05, "kill_forgets": ret.get("drop", 0.0) > 0.20,
            "healthy": bank["health"]["units_used"] >= 0.9 and bank["health"]["top_unit_share"] <= 0.10,
            "spikes_hold": sp["registers"] >= bank["registers"] - 0.01}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--inputs", default="w,e")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--backend", choices=("grilly", "numpy"), default="grilly")
    ap.add_argument("--lr", type=float, default=0.02)
    a = ap.parse_args()
    global BACKEND, LR
    BACKEND, LR = a.backend, a.lr
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[v] = str(a.threads)
    import random
    from register_data_0111 import cache_docs, people_docs, tone_set
    n_stream, n_fit, n_test = (20, 10, 10) if a.quick else (100, 50, 50)
    t_fit, t_test = (20, 10) if a.quick else (150, 100)
    n = n_stream + n_fit + n_test
    docs = cache_docs(a.cache, a.tokenizer, n, seed=a.seed)
    people, used = people_docs(n, seed=a.seed)
    docs.update(people)
    tone = tone_set(t_fit, t_test, used, seed=a.seed)
    rng = random.Random(a.seed)
    reg = {}
    for c, ts in docs.items():
        ts = list(ts)
        rng.shuffle(ts)
        reg[c] = {"stream": ts[:n_stream], "fit": ts[n_stream:n_stream + n_fit], "test": ts[n_stream + n_fit:n]}
    order = [t for s in reg.values() for t in s["stream"]]
    rng.shuffle(order)
    out = {"order": "0111", "date": datetime.date.today().isoformat(), "quick": a.quick, "seed": a.seed,
           "backend": a.backend, "lr": a.lr,
           "threads": a.threads, "registers": {c: {k: len(v) for k, v in s.items()} for c, s in reg.items()},
           "tone": {g: [len(f), len(t)] for g, (f, t) in tone.items()}, "inputs": {}}
    for kind in a.inputs.split(","):
        inp = Inputs(kind)
        r = {}
        for arm in ARMS:
            t0 = time.perf_counter()
            r[arm] = run_arm(arm, inp, reg, tone, order, a.seed)
            print(kind, arm, json.dumps(r[arm]), f"{time.perf_counter() - t0:.0f} s", flush=True)
        r["retention"] = {arm: retention(arm, inp, reg, a.seed, random.Random(a.seed + 1)) for arm in LEARNS}
        print(kind, "retention", json.dumps(r["retention"]), flush=True)
        r["lines"] = lines(r)
        print(kind, "lines", json.dumps(r["lines"]), flush=True)
        out["inputs"][kind] = r
    tag = "" if a.lr == 0.02 else f"_lr{a.lr:g}"
    name = f"exp_0111_register_{out['date']}_{a.backend}_{a.inputs.replace(',', '')}{tag}{'_quick' if a.quick else ''}.json"
    (ROOT / "validation" / "logs" / name).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", name)


if __name__ == "__main__":
    main()
