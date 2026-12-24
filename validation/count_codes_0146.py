"""validation/count_codes_0146.py -- order 0146's count before the target is ruled (Cowork, 2026-12-24, second amendment).

The pool: the items with the most Wikipedia articles (0144's ranking, ``wikipedias_per_item.npy``), taken in that order
with an English label (else ``mul``) from the hot store; Wikimedia's own pages (a label starting ``Category:``,
``Template:`` and the like, and 0144's INTERNAL ids) are left out. Each item's code under T1 is its English label
through the production fast-word table (``FastWordEncoder.encode``, then the argmax of each of the 80 blocks); under T2
it is the seeded one-hot code of ``"e:<QID>"`` (``signal_code``'s hash, namespaced ``e:``). Counted, per pool size:
1. items, distinct labels, distinct T1 codes;
2. the share of labels whose heaviest word (highest IDF; the table's default IDF for a word it lacks) is in the table;
3. the share of blocks whose T1 phase is that word's signal bin;
4. on 2,000 items drawn with ``--seed``: the largest block agreement with any pool item of another label, and the
   share at 40 or more of 80 and at 80 of 80 (T1, and T2 beside it).
Counts only go to the log (with a few example pairs: Wikidata labels, CC0).

    python validation/count_codes_0146.py --pools 100000 1000000 --out validation/logs/codes_0146_<date>.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
__wiring__ = "STANDALONE"

K, L = 80, 128
NOT_ENTITY = ("Category:", "Template:", "Wikipedia:", "Portal:", "Help:", "Module:", "Draft:", "Wikinews:")


def e_code(qid: str) -> np.ndarray:
    """T2: the seeded bin a block for ``"e:<QID>"`` (``signal_code``'s hash with the ``e:`` namespace)."""
    digest = hashlib.blake2b(f"e:{qid}".encode("utf-8"), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "little") % (2**63)).integers(0, L, size=K).astype(np.uint8)


def sig_bins(word: str) -> np.ndarray:
    digest = hashlib.blake2b(f"w:{word}".encode("utf-8"), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "little") % (2**63)).integers(0, L, size=K).astype(np.uint8)


def pool_items(n: int, wp, ask, internal) -> tuple[list[str], list[str], dict]:
    """The first ``n`` items by Wikipedia count that have an English (or mul) label and are not Wikimedia's pages."""
    qids, labels, why = [], [], collections.Counter()
    order = np.argsort(wp)[::-1]
    i = 0
    while len(qids) < n and i < len(order):
        batch = [f"Q{int(x)}" for x in order[i:i + 2000]]
        i += 2000
        got = ask({"op": "labels", "ids": batch, "lang": "en"}) or {}
        miss = [q for q in batch if not isinstance(got.get(q), str)]
        if miss:
            got.update({q: v for q, v in (ask({"op": "labels", "ids": miss, "lang": "mul"}) or {}).items()
                        if isinstance(v, str)})
        for q in batch:
            lab = got.get(q)
            if not isinstance(lab, str) or not lab.strip():
                why["no_label"] += 1
            elif q in internal or lab.startswith(NOT_ENTITY):
                why["wikimedia_page"] += 1
            else:
                qids.append(q)
                labels.append(lab)
            if len(qids) >= n:
                break
    return qids, labels, dict(why)


def codes_t1(enc, labels: list[str]) -> tuple[np.ndarray, dict]:
    from cubbyllm.worlds.fast_words import split_words
    out = np.zeros((len(labels), K), dtype=np.uint8)
    in_table = blocks_sig = no_word = 0
    for j, lab in enumerate(labels):
        words = sorted(split_words(lab))
        if not words:
            no_word += 1
            continue
        out[j] = enc.encode(lab).argmax(axis=1).astype(np.uint8)
        heavy = max(words, key=lambda w: (enc._idf.get(w, enc.default_idf), w))
        in_table += heavy in enc._vec
        blocks_sig += int((out[j] == sig_bins(heavy)).sum())
    n = max(1, len(labels) - no_word)
    return out, {"labels_with_no_word": no_word, "heaviest_word_in_table": round(in_table / n, 4),
                 "blocks_on_heaviest_signal_bin": round(blocks_sig / (n * K), 4)}


def agreement(codes: np.ndarray, labels: list[str], picks: np.ndarray, label_ids: np.ndarray, examples: int = 8):
    """For each pick: the most blocks it shares with a pool item of another label."""
    best, ex = np.zeros(len(picks), dtype=np.int32), []
    for t, j in enumerate(picks):
        same = (codes == codes[j]).sum(axis=1, dtype=np.int32)
        same[label_ids == label_ids[j]] = -1
        o = int(same.argmax())
        best[t] = same[o]
        if best[t] >= 40 and len(ex) < examples:
            ex.append({"a": labels[j], "b": labels[o], "blocks": int(best[t])})
    return best, ex


def summary(best: np.ndarray) -> dict:
    return {"max_agreement": {"mean": round(float(best.mean()), 2), "median": float(np.median(best)),
                              "p99": float(np.percentile(best, 99)), "max": int(best.max())},
            "share_ge_40": round(float((best >= 40).mean()), 4), "share_eq_80": round(float((best >= 80).mean()), 4)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pools", type=int, nargs="+", default=[100_000, 1_000_000])
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=146)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    from cubbyllm.worlds.fast_words import FastWordEncoder
    sys.path.insert(0, str(ROOT / "validation" / "builders"))
    from core_facts_0144 import INTERNAL
    t0 = time.time()
    store = value("CUBBY_WD_STORE")
    wp = np.load(os.path.join(os.path.dirname(os.path.normpath(store)), "wikidata_sitelinks", "wikipedias_per_item.npy"))
    client = StoreClient(value("CUBBY_WDSTORE_EXE"), store)
    qids, labels, why = pool_items(max(a.pools), wp, client.ask, INTERNAL)
    client.close()
    t_pool = time.time() - t0
    enc = FastWordEncoder.from_npz(pathlib.Path(value("CUBBY_MODELS")) / "fastword_table_v4.npz")
    t1, words = codes_t1(enc, labels)
    t2 = np.stack([e_code(q) for q in qids])
    rep = {"order": "0146", "what": "the count before the target is ruled (Cowork, 2026-12-24, second amendment)",
           "table": "fastword_table_v4.npz", "table_words": len(enc._vec), "k": K, "l": L,
           "pool_rule": "items by Wikipedia count (0144's ranking), English label else mul, Wikimedia pages out",
           "left_out_on_the_way": why, "seed": a.seed, "draws": a.draws, "pools": {}}
    for n in sorted(a.pools):
        n = min(n, len(qids))
        lab, c1, c2 = labels[:n], t1[:n], t2[:n]
        uniq = {}
        label_ids = np.array([uniq.setdefault(x, len(uniq)) for x in lab], dtype=np.int64)
        codes_distinct = len({bytes(r) for r in c1})
        _, w = codes_t1(enc, lab) if n != len(labels) else (None, words)
        picks = np.random.default_rng(a.seed).choice(n, size=min(a.draws, n), replace=False)
        b1, ex1 = agreement(c1, lab, picks, label_ids)
        b2, _ = agreement(c2, lab, picks, label_ids)
        same_label = collections.Counter(label_ids.tolist())
        rep["pools"][str(n)] = {
            "items": n, "distinct_labels": len(uniq), "distinct_t1_codes": codes_distinct,
            "items_sharing_a_label": int(sum(v for v in same_label.values() if v > 1)),
            **w, "t1": summary(b1), "t2_e_qid": summary(b2), "t1_examples_ge_40": ex1}
        print(n, json.dumps(rep["pools"][str(n)], ensure_ascii=False)[:600], flush=True)
    rep["seconds"] = {"pool": round(t_pool), "all": round(time.time() - t0)}
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
