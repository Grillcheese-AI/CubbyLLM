"""cubbyllm/affect/tone_read.py -- order 0113: a fast ``They seem:`` read, 0112's readout behind ModelAppraiser's
interface.

`perception.ModelAppraiser` asks the trunk for a turn's emotion and generates up to 24 tokens. `FastAppraiser` reads
the same thing (GoEmotions' 28 labels, then the petal) from the turn's own codes, in milliseconds:

- **the codes** (`Codes`, 0112's ``wie``): the word table's codes with their IDF weight, averaged over the turn's
  words and unit-normed, beside the ear's codes averaged over its sentences and unit-normed, side by side over sqrt 2;
- **the reader**: a multinomial logistic regression over them, fit by ``validation/exp_0113_they_seem.py`` on
  GoEmotions' train split (its single-label comments) and kept under ``$CUBBY_MODELS/tone_0113/`` with its codes'
  versions; a reader fit on other codes refuses to load;
- **the read**: the first label, and a second only when its probability is at least half the first's (never
  ``neutral`` as a second, so ``neutral`` stands alone when it leads); the petal by `mood.LABEL_PETAL`. The drives
  are lifted by `ModelAppraiser.signals` itself (inherited), so the `They seem:` line and the mood take the first
  label exactly as they take the trunk's.
- **French turns** go to ``fallback`` (the trunk's `ModelAppraiser`; there is no human-labelled French set here), and
  so does the care path: ``care_reader`` is the fallback, so 0080's read stays the trunk's.

The scores run on the card through `ops/grilly_readout` (``backend="card"``) or in numpy (``"numpy"``): the same
weights, pinned equal by a test.

Wired: WIRED behind ``CB_TONE_READ=1`` (``cubby_serve/cli.py``: `install`); off, the server as before.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time

import numpy as np

from .ear import Ear, features
from .mood import LABEL_PETAL
from .perception import ModelAppraiser

__wiring__ = "WIRED"
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")
EAR_CACHE = 50_000          # the ear keeps a code per feature (8 KB each): cleared past this many
_PROBES = ("the", "happy", "sad", "angry", "thanks", "love", "hate", "cubby", "zzqxv")


def on() -> bool:
    return os.environ.get("CB_TONE_READ", "0") == "1"


def model_dir() -> str:
    from ..local_paths import expand
    return expand("$CUBBY_MODELS/tone_0113")


def _unit(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-8)


class Codes:
    """A text -> the reader's input row (0112's ``wie``). ``enc``: the served `FastWordEncoder` when there is one (the
    v4 table is 1.1 GB); else the v4 table is loaded."""

    def __init__(self, enc=None) -> None:
        from ..snn.afferent import words
        if enc is None:
            from ..worlds.fact_pool import V4_TABLE
            from ..worlds.fast_words import FastWordEncoder
            enc = FastWordEncoder.from_npz(str(V4_TABLE))
        self.enc, self.words, self.ear = enc, words, Ear()          # no lexicon: the hashed codes only
        self.d = enc.k * enc.l
        self.scale = 1.0 / max(max(enc._idf.values(), default=1.0), enc.default_idf)
        self.dim = self.d + self.ear.dim

    def __call__(self, text: str) -> np.ndarray:
        ws = self.words(text)
        W = (np.stack([self.enc.encode(w).reshape(-1) for w in ws]) * np.float32(self.scale) if ws
             else np.zeros((1, self.d), np.float32))
        ss = [s for s in _SENT.split(text) if s.strip()] or [text]
        e = _unit(np.mean([self.ear_code(s) for s in ss], 0))
        if len(self.ear._codes) > EAR_CACHE:
            self.ear._codes.clear()
        return (np.concatenate([_unit(W.mean(0)), e]) / np.sqrt(2.0)).astype(np.float32)

    def ear_code(self, sentence: str) -> np.ndarray:
        """`Ear.code` (no lexicon) by weight group: each group's +-1 codes summed as integers, then weighted. The same
        code to float rounding (a test pins it), in about half the time."""
        fs = features(sentence)
        acc = np.zeros(self.ear.dim, np.float64)
        for wt in {w for _, w in fs}:
            acc += wt * np.stack([self.ear._fcode(f) for f, w in fs if w == wt]).sum(0, dtype=np.int32)
        n = float(np.linalg.norm(acc))
        return (acc / n if n else acc).astype(np.float32)

    def rows(self, texts) -> np.ndarray:
        return np.stack([self(t) for t in texts]) if len(texts) else np.zeros((0, self.dim), np.float32)

    def version(self) -> dict:
        """What the reader was fit on: the word table's hash (its shape, its IDF table and a few words' codes, so the
        1.1 GB file is not read twice), the word codes' and the ear's dimensions."""
        h = hashlib.sha256(f"{self.enc.k},{self.enc.l},{self.enc.default_idf!r}".encode())
        for w in sorted(self.enc._idf):
            h.update(f"{w}:{self.enc._idf[w]!r};".encode())
        for w in _PROBES:
            h.update(np.ascontiguousarray(self.enc.encode(w), np.float32).tobytes())
        return {"word_table": h.hexdigest(), "word_dim": self.d, "ear_dim": self.ear.dim,
                "scale": self.scale}


def save(path: str, W: np.ndarray, b: np.ndarray, labels, codes_version: dict, **fit) -> None:
    """The reader's two files: ``reader.npz`` (W, b) and ``meta.json`` (labels, the codes' versions, how it was fit)."""
    os.makedirs(path, exist_ok=True)
    np.savez(os.path.join(path, "reader.npz"), W=np.asarray(W, np.float32), b=np.asarray(b, np.float32))
    with open(os.path.join(path, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({"order": "0113", "labels": list(labels), "codes": codes_version, "fit": fit}, f, indent=1)


class FastAppraiser(ModelAppraiser):
    """The trunk's read, by the reader. `read` and `last` as `ModelAppraiser` has them; `signals` is its own."""

    def __init__(self, fallback=None, path: str | None = None, codes: Codes | None = None,
                 backend: str = "numpy") -> None:
        path = path or model_dir()
        with open(os.path.join(path, "meta.json"), encoding="utf-8") as f:
            self.meta = json.load(f)
        z = np.load(os.path.join(path, "reader.npz"))
        self.W, self.b = z["W"].astype(np.float32), z["b"].astype(np.float32)
        self.labels = tuple(self.meta["labels"])
        self.codes = codes if codes is not None else Codes()
        have, want = self.codes.version(), self.meta["codes"]
        bad = [k for k in ("word_table", "word_dim", "ear_dim") if have[k] != want.get(k)]
        if bad:
            raise ValueError(f"the tone reader in {os.path.basename(path)} was fit on other codes "
                             f"({', '.join(bad)} differ): refused")
        if self.W.shape != (len(self.labels), self.codes.dim) or any(x not in LABEL_PETAL for x in self.labels):
            raise ValueError(f"the tone reader's shape {self.W.shape} or labels do not fit its codes: refused")
        if backend not in ("numpy", "card"):
            raise ValueError("backend must be 'numpy' or 'card'")
        self.fallback, self.backend = fallback, backend
        self._card = None
        if backend == "card":
            from ..ops.grilly_readout import Readout
            self._card = Readout.from_weights(self.W, self.b)
        self.last: dict = {}

    @property
    def care_reader(self):
        """What `speech/care.py` asks (0080): the trunk's read, never this one (order 0113, step 4)."""
        return self.fallback

    def scores(self, X: np.ndarray) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, np.float32))
        return self._card.scores(X) if self._card is not None else X @ self.W.T + self.b

    def probs(self, text: str) -> np.ndarray:
        s = self.scores(self.codes(text))[0].astype(np.float64)
        p = np.exp(s - s.max())
        return p / p.sum()

    def read(self, text: str, lang: str = "en") -> dict:
        if lang != "en":
            if self.fallback is None:
                self.last = {"label": None, "petal": None, "reader": "none"}
            else:
                self.last = {**self.fallback.read(text, lang), "reader": "trunk"}
            return self.last
        t0 = time.perf_counter()
        p = self.probs(text)
        i, j = (int(k) for k in np.argsort(-p)[:2])
        first, second = self.labels[i], self.labels[j]
        labels = [first] + ([second] if "neutral" not in (first, second) and p[j] >= 0.5 * p[i] else [])
        self.last = {"label": first, "labels": labels, "petal": LABEL_PETAL[first], "p": round(float(p[i]), 3),
                     "reader": "fast", "ms": round(1000 * (time.perf_counter() - t0), 3)}
        return self.last


def install(chat, enc=None, backend: str = "numpy", path: str | None = None) -> FastAppraiser:
    """``CB_TONE_READ=1``: the chat's appraiser becomes the fast one; the one it had (the trunk's, or None) stays
    behind it for French turns and the care path."""
    chat.appraiser = FastAppraiser(fallback=getattr(chat, "appraiser", None), path=path, codes=Codes(enc),
                                   backend=backend)
    return chat.appraiser


__all__ = ["Codes", "FastAppraiser", "install", "model_dir", "on", "save"]
