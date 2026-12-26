"""world_leak_scan_0144 -- the world-leak set's screen (order 0144, item 5; Cowork, 2026-12-26 01:37: "the world-leak
set's 200 facts must appear in no reality-tagged shard"): a candidate leaves when any reality-tagged text names its
subject and its value within ``WINDOW`` tokens.

- **Names, as tokens:** every label and alias (English, French, ``mul``; 3 characters or more) of the subject and the
  value, each as the tokenizer encodes it after a space and at a line's start. A name both sides share is no
  evidence and is left out of that fact's check. ``--specific``: each language's label and only the aliases of two
  words or more (a lone first name meets another everywhere).
- **The match:** a table of first tokens picks the places a name can start; there each name length's polynomial hash
  is looked up, and a hit is confirmed token by token. Chunks overlap by the longest name.
- **The window:** ``WINDOW`` tokens (100: 300 characters is about 70 tokens of English), within one document's
  text or across a boundary, which only removes more.
- **What is scanned:** the reality-tagged token shards (``--shard NAME=PATH``: Wikipedia, wikibooks, verified facts,
  papers, legal, the dev facts), 0109's entity lines' reality documents (``--entities PATH --entity-worlds NPZ``:
  the fiction ones are skipped) and text folders (``--texts NAME=DIR``: books' factual domains, tokenized here, each
  file apart). The shards are the full ones (the token cache's files, held-out tails included), not a staged slice.
- **Light:** a shard is read ``CHUNK`` tokens at a time from the file, never mapped (Cowork, 02:43: a job of several
  GB is heavy while another session reads); a text file is tokenized and screened alone.

Written: ``--kept`` (local), the candidates no reality text names together; ``--log``, the counts by source.

Wired: STANDALONE (`world_leak_0144 pick` reads ``--kept``).
"""
from __future__ import annotations

import argparse
import collections
import json
import os

import numpy as np

__wiring__ = "STANDALONE"
WINDOW, CHUNK, P = 100, 1 << 24, np.uint64(1_000_003)   # 16M tokens a read: a light job (Cowork, 02:43)


def sequences(cands: list[dict], enc, specific: bool = False) -> tuple[list[tuple], list[set], list[set]]:
    """Every name's id sequences, and each candidate's subject and value sequences (shared ones left out).
    ``specific``: a language's label (its list's first) and the aliases of two words or more only: a lone first name
    ("Jane", "Elizabeth") meets another everywhere."""
    seqs, at, subj, val = [], {}, [], []
    for c in cands:
        sides = []
        for side in ("subject", "value"):
            got = set()
            for ts in c["names"][side].values():
                for k, t in enumerate(ts):
                    if len(t) < 3 or (specific and k and " " not in t.strip()):
                        continue
                    for s in (" " + t, t):
                        ids = tuple(enc(s))
                        if ids and ids not in at:
                            at[ids] = len(seqs)
                            seqs.append(ids)
                        if ids:
                            got.add(at[ids])
            sides.append(got)
        both = sides[0] & sides[1]
        subj.append(sides[0] - both)
        val.append(sides[1] - both)
    return seqs, subj, val


def _hash(part: np.ndarray, at: np.ndarray, n: int) -> np.ndarray:
    h = np.zeros(len(at), np.uint64)
    with np.errstate(over="ignore"):
        for k in range(n):
            h = h * P + part[at + k].astype(np.uint64)
    return h


class Table:
    def __init__(self, seqs: list[tuple], vocab: int):
        self.seqs = seqs
        self.first = np.zeros(vocab, bool)
        self.by = {}
        for n in sorted({len(s) for s in seqs}):
            idx = np.array([i for i, s in enumerate(seqs) if len(s) == n], np.int64)
            arr = np.array([seqs[i] for i in idx], np.uint64).reshape(len(idx), n)
            h = np.zeros(len(idx), np.uint64)
            with np.errstate(over="ignore"):
                for k in range(n):
                    h = h * P + arr[:, k]
            o = np.argsort(h)
            self.by[n] = (h[o], idx[o])
        for s in seqs:
            self.first[s[0]] = True
        self.width = max((len(s) for s in seqs), default=1)

    def find(self, part: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
        """(sequence index, start) of every name starting in ``part[:n]`` and ending inside ``part``."""
        cand = np.flatnonzero(self.first[np.minimum(part[:n], len(self.first) - 1)] & (part[:n] < len(self.first)))
        out_s, out_p = [], []
        for L, (hs, idx) in self.by.items():
            at = cand[cand + L <= len(part)]
            h = _hash(part, at, L)
            j = np.minimum(np.searchsorted(hs, h), len(hs) - 1)
            ok = hs[j] == h
            for p, i in zip(at[ok].tolist(), idx[j[ok]].tolist()):
                if tuple(part[p:p + L].tolist()) == self.seqs[i]:
                    out_s.append(i)
                    out_p.append(p)
        return np.array(out_s, np.int64), np.array(out_p, np.int64)


def parts_of(a: np.ndarray, chunk: int, width: int):
    """(start, the chunk with ``width`` tokens past it, its own length) over an array."""
    for lo in range(0, len(a), chunk):
        yield lo, np.asarray(a[lo:lo + chunk + width]), min(chunk, len(a) - lo)


def file_parts(path: str, chunk: int, width: int):
    """``parts_of`` read from a ``.u32`` with ``np.fromfile``: one chunk in memory, no mapping (Cowork, 02:43: a job
    of several GB is heavy while another session reads on the card; mapped pages count)."""
    total = os.path.getsize(path) // 4
    with open(path, "rb") as f:
        for lo in range(0, total, chunk):
            f.seek(lo * 4)
            yield lo, np.fromfile(f, dtype=np.uint32, count=min(chunk + width, total - lo)), min(chunk, total - lo)


def heads_from(path: str, eos: int, chunk: int = CHUNK) -> np.ndarray:
    out = [np.zeros(1, np.int64)]
    for lo, part, n in file_parts(path, chunk, 0):
        e = np.flatnonzero(part[:n] == eos) + 1 + lo
        out.append(e)
    h = np.concatenate(out)
    return h[h < os.path.getsize(path) // 4]


def scan_parts(parts, table: Table, keep=None, got=None) -> dict:
    """{sequence: global starts} over ``parts`` (``parts_of``'s triples); ``keep(pos) -> mask`` drops some hits."""
    got = collections.defaultdict(list) if got is None else got
    for lo, part, n in parts:
        s, p = table.find(part, n)
        p = p + lo
        if keep is not None and len(p):
            m = keep(p)
            s, p = s[m], p[m]
        for i, x in zip(s.tolist(), p.tolist()):
            got[i].append(x)
    return got


def sorted_hits(got: dict) -> dict:
    return {i: np.asarray(sorted(v), np.int64) for i, v in got.items()}


def scan(a: np.ndarray, table: Table, keep=None, chunk: int = CHUNK) -> dict:
    """{sequence: sorted global starts} over the token array ``a``; ``keep(pos) -> bool mask`` drops some hits."""
    return sorted_hits(scan_parts(parts_of(a, chunk, table.width), table, keep))


def leaks(subj: list[set], val: list[set], found: dict, window: int = WINDOW) -> set[int]:
    """The candidates whose subject and value start within ``window`` tokens of each other."""
    out = set()
    for f, (sa, va) in enumerate(zip(subj, val)):
        a = [found[i] for i in sa if i in found]
        b = [found[i] for i in va if i in found]
        if not a or not b:
            continue
        a, b = np.sort(np.concatenate(a)), np.sort(np.concatenate(b))
        j = np.clip(np.searchsorted(b, a), 1, len(b) - 1) if len(b) > 1 else np.zeros(len(a), np.int64)
        d = np.minimum(np.abs(b[j] - a), np.abs(b[np.maximum(j - 1, 0)] - a))
        if (d <= window).any():
            out.add(f)
    return out


def text_parts(dirs: list[str], enc_batch, gap: int):
    """A text folder's files, tokenized one at a time, as ``parts_of``'s triples; each file starts ``gap`` past the
    last one's end, so no window crosses two files. ``stats`` counts the files and tokens."""
    lo = 0
    for d in dirs:
        for root, _ds, files in os.walk(d):
            for f in sorted(files):
                if f.endswith(".txt"):
                    text = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
                    ids = [x for e in enc_batch([text[i:i + 200_000] for i in range(0, len(text), 200_000)]) for x in e]
                    part = np.asarray(ids, np.uint32)
                    TEXT_STATS["files"] += 1
                    TEXT_STATS["tokens"] += len(part)
                    yield lo, part, len(part)
                    lo += len(part) + gap


TEXT_STATS: collections.Counter = collections.Counter()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--kept", required=True)
    ap.add_argument("--log", default=None)
    ap.add_argument("--shard", action="append", default=[], help="NAME=PATH, a reality-tagged .u32")
    ap.add_argument("--entities", default=None)
    ap.add_argument("--entity-worlds", default=None)
    ap.add_argument("--texts", action="append", default=[], help="NAME=DIR[;DIR...], text read as reality")
    ap.add_argument("--window", type=int, default=WINDOW)
    ap.add_argument("--specific", action="store_true", help="labels and aliases of two words or more (sequences)")
    a = ap.parse_args(argv)
    from tokenizers import Tokenizer
    tk = Tokenizer.from_file(a.tokenizer)
    enc = lambda s: tk.encode(s, add_special_tokens=False).ids  # noqa: E731
    cands = [json.loads(t) for t in open(a.candidates, encoding="utf-8") if t.strip()]
    seqs, subj, val = sequences(cands, enc, a.specific)
    table = Table(seqs, tk.get_vocab_size())
    out, gone = {"candidates": len(cands), "names": len(seqs), "window_tokens": a.window, "specific": a.specific,
                 "by_source": {}}, set()
    sources = [(n, p, None) for n, p in (s.split("=", 1) for s in a.shard)]
    if a.entities:
        z = np.load(a.entity_worlds)
        worlds = z["worlds"]
        eos = tk.token_to_id("</s>")
        sources.append(("entities", a.entities, (worlds, eos)))
    for name, path, ew in sources:
        keep = None
        if ew is not None:
            heads = heads_from(path, ew[1])
            keep = lambda p, h=heads, w=ew[0]: w[np.searchsorted(h, p, side="right") - 1] == 0  # noqa: E731
        hit = leaks(subj, val, sorted_hits(scan_parts(file_parts(path, CHUNK, table.width), table, keep)), a.window)
        out["by_source"][name] = {"tokens": int(os.path.getsize(path) // 4), "leaks": len(hit)}
        gone |= hit
        print(name, out["by_source"][name], flush=True)
    for spec in a.texts:
        name, dirs = spec.split("=", 1)
        TEXT_STATS.clear()
        enc_batch = lambda ps: [e.ids for e in tk.encode_batch(ps, add_special_tokens=False)]  # noqa: E731
        found = sorted_hits(scan_parts(text_parts(dirs.split(";"), enc_batch, a.window + 1), table))
        hit = leaks(subj, val, found, a.window)
        out["by_source"][name] = {"files": TEXT_STATS["files"], "tokens": TEXT_STATS["tokens"], "leaks": len(hit)}
        gone |= hit
        print(name, out["by_source"][name], flush=True)
    kept = [c for i, c in enumerate(cands) if i not in gone]
    with open(a.kept, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in kept)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from world_leak_0144 import fact_key
    out.update(leaked=len(gone), kept=len(kept), candidate_facts=len({fact_key(c) for c in cands}),
               kept_facts=len({fact_key(c) for c in kept}),
               kept_by_property=dict(collections.Counter(c["pid"] for c in kept)))
    if a.log:
        json.dump(out, open(a.log, "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: out[k] for k in ("candidates", "names", "leaked", "kept", "candidate_facts", "kept_facts")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
