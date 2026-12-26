"""kbtxt_fiction_0144 -- order 0144, step 3: how much of ``kbtxt`` is fiction (Cowork, 2026-12-25 22:25).

``world_lines_0144.WORLDS`` sends ``kbtxt`` to ``world: reality``, which holds only if the shard holds no fiction.
``books`` was split by its domain folders (the book classification's ``fiction`` against the factual domains);
``kbtxt``'s files never went through that classification (3 of its files did). So this counts ``kbtxt``'s fiction
with a signal calibrated on ``books``' own split:

- a window of each file (``WINDOW`` bytes from 10% in, past the front matter) gives five rates: lines opening on a
  quotation mark, speech verbs, third- and first-person pronouns a thousand words, and digits a thousand characters;
- a logistic fit on a seeded sample of the ``fiction`` folder against the factual folders (``NEG``), held to a
  5-fold cross-validated precision and recall, then applied to every ``kbtxt`` file;
- tokens are estimated from bytes at the shard's own ratio (the manifest's 339,332,444 tokens over the root
  files' bytes).

The log holds counts, bytes, tokens and the fit's figures, and no title (the files are held, not cleared).

  python validation/builders/kbtxt_fiction_0144.py --domains <books' domains folder> --kbtxt <the kbtxt folder> \
      --out validation/logs/kbtxt_fiction_0144_<date>.json

Wired: STANDALONE (a count for a ruling; nothing imports it).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re

import numpy as np

__wiring__ = "STANDALONE"

WINDOW = 65536
NEG = ("factual_books", "history", "general_science", "religion", "political_science", "philosophy", "psychology",
       "health", "art", "reference")
SHARD_TOKENS = 339_332_444            # kbtxt in the corpus manifest (disk-verified 2026-08-14)
QUOTE = re.compile(r'^\s*["\u201c\u2018\u00ab\'-]')
SAID = re.compile(r"\b(said|asked|replied|whispered|shouted|muttered|cried|answered|nodded|grinned)\b", re.I)
THIRD = re.compile(r"\b(he|she|him|her)\b", re.I)
FIRST = re.compile(r"\b(i|me|my)\b")
WORD = re.compile(r"\w+")


def features(path: str) -> np.ndarray | None:
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(min(size // 10, max(0, size - WINDOW)))
        text = f.read(WINDOW).decode("utf-8", "ignore")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    words = len(WORD.findall(text))
    if words < 500 or not lines:
        return None
    k = 1000.0 / words
    return np.array([sum(bool(QUOTE.match(ln)) for ln in lines) / len(lines), len(SAID.findall(text)) * k,
                     len(THIRD.findall(text)) * k, len(FIRST.findall(text)) * k,
                     sum(c.isdigit() for c in text) * 1000.0 / len(text)])


def files(folder: str, recurse: bool) -> list[str]:
    if not recurse:                                       # the texts only (a domain folder keeps Gutenberg's json too)
        return sorted(os.path.join(folder, n) for n in os.listdir(folder)
                      if n.endswith(".txt") and os.path.isfile(os.path.join(folder, n)))
    return sorted(os.path.join(d, n) for d, _s, ns in os.walk(folder) for n in ns if n.endswith(".txt"))


def fit(x: np.ndarray, y: np.ndarray, steps: int = 3000, lr: float = 0.5) -> tuple[np.ndarray, np.ndarray, float]:
    mu, sd = x.mean(0), x.std(0) + 1e-9
    z = (x - mu) / sd
    w, b = np.zeros(z.shape[1]), 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(z @ w + b)))
        w -= lr * (z.T @ (p - y) / len(y) + 1e-3 * w)
        b -= lr * float((p - y).mean())
    return w / sd, mu, b                                  # score() takes x - mu against w / sd


def score(x: np.ndarray, w: np.ndarray, mu: np.ndarray, b: float) -> np.ndarray:
    return 1 / (1 + np.exp(-((x - mu) @ w + b)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--domains", required=True)
    ap.add_argument("--kbtxt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-class", type=int, default=400)
    a = ap.parse_args()
    rng = random.Random(144)
    pos = rng.sample(files(os.path.join(a.domains, "fiction"), False), a.per_class)
    neg_all = [p for d in NEG if os.path.isdir(os.path.join(a.domains, d)) for p in files(os.path.join(a.domains, d), False)]
    neg = rng.sample(neg_all, a.per_class)
    rows = [(features(p), 1) for p in pos] + [(features(p), 0) for p in neg]
    rows = [(f, t) for f, t in rows if f is not None]
    x, y = np.stack([f for f, _ in rows]), np.array([t for _, t in rows], float)
    order = np.random.default_rng(144).permutation(len(y))
    tp = fp = fn = tn = 0
    for k in range(5):                                    # 5-fold: the fit's precision and recall on books' split
        test = order[k::5]
        train = np.setdiff1d(order, test)
        w, mu, b = fit(x[train], y[train])
        got = score(x[test], w, mu, b) >= 0.5
        tp += int((got & (y[test] == 1)).sum()); fp += int((got & (y[test] == 0)).sum())
        fn += int((~got & (y[test] == 1)).sum()); tn += int((~got & (y[test] == 0)).sum())
    w, mu, b = fit(x, y)
    out = {"order": "0144", "what": "kbtxt's fiction, by a signal calibrated on books' split (fiction against "
                                    f"{', '.join(NEG)})", "window_bytes": WINDOW,
           "calibration": {"fiction": int(y.sum()), "factual": int(len(y) - y.sum()),
                           "precision": round(tp / max(1, tp + fp), 3), "recall": round(tp / max(1, tp + fn), 3),
                           "accuracy": round((tp + tn) / len(y), 3)}}
    root = files(a.kbtxt, False)
    sub = sorted(set(files(a.kbtxt, True)) - set(root))
    ratio = SHARD_TOKENS / sum(os.path.getsize(p) for p in root)
    for name, group in (("root", root), ("subfolders", sub)):
        n = fic = short = 0
        b_all = b_fic = 0
        for p in group:
            f = features(p)
            size = os.path.getsize(p)
            n += 1; b_all += size
            if f is None:
                short += 1
                continue
            if score(f[None], w, mu, b)[0] >= 0.5:
                fic += 1; b_fic += size
        out[name] = {"files": n, "fiction_files": fic, "too_short": short, "bytes": b_all, "fiction_bytes": b_fic,
                     "fiction_share_of_bytes": round(b_fic / max(1, b_all), 3),
                     "fiction_tokens_est": int(b_fic * ratio)}
    out["in_the_shard"] = ("the root's files: the order counts kbtxt at 2,157 files; whether the subfolders' files "
                           "are in the shard is not settled here")
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
