"""Order 0146, item 3: the qFHRR head's targets -- every mention whose QID is known in 0109's entity shard, the token
whose hidden state predicts it, its item, and the held-out split, fixed by seeded hashes before any run.

Three passes, the third checked token by token against the shard:
1. **Labels** (0109's own two passes over the store): the items the facts name, then their labels.
2. **Spans** (the store again): each entity's doc as 0109 wrote it, with every mention's characters and QID
   (``qfhrr_spans_0146``). Written in 0109's 256 buckets, with an 8-byte hash of the doc.
3. **Positions** (the buckets in the shard's order: 01 to ff, then 00, each by its hash, an entity once):
   - The doc must equal 0109's bucket's doc (by hash), or its mentions are left out and counted.
   - Each doc is encoded with offsets. Its ids must equal the shard's at its place, followed by ``</s>``, or the
     build stops.
   - A mention's predicting token is the one before its first token (``pos``). A mention whose first token also
     holds a character before it that is not a space is not token-aligned, and is left out and counted.
     ``len`` is its token count.

**The split** (whole docs): ``0`` train, every doc outside 0109's held-out tail (bucket ``00``, never trained on).
In the tail, ``1`` dev when SHA-256 of ``0146:split:<QID>`` starts 0-7, else ``2`` held-out. The speak-or-refuse
threshold is set on dev, then read once on held-out.

**The pool** is every item with a mention, sorted by its Q-number. Its codes are T2 (``qfhrr_codes.entity_bins``);
``pool.seen`` marks the items that are a target in a train mention. An unseen one can't be guessed (chance), so it is
read apart.

Written to ``<out>/``: ``entities.qfhrr.{pos.u32, item.i32, kind.u8, len.u8, split.u8, lab.u64, shared.u8}`` (one row
a mention, by position; ``lab`` hashes the mention's case-folded text, ``shared`` marks a text several items are named
by, set for dev and held-out mentions only, the ones the read sets apart), ``pool.{qid.u32, codes.u8, seen.u8}``,
``meta.json``. The kinds are ``qfhrr_codes.KINDS``.

Arm B's two (Cowork, 2026-12-25 07:35; the files above unchanged by them): ``entities.qfhrr.prop.u8``, a fact
mention's property as its index in 0109's order (``qfhrr_spans_0146.NO_PROP`` off a fact), and
``entities.qfhrr.subj.i32``, the doc's own entity as a pool index (-1 when none of its mentions was kept). A fact
mention is then the fact (subject, property, value).

  python validation/builders/qfhrr_targets_0146.py <entities_all.jsonl> <0109's shard dir> <out dir> --tokenizer <json>
         [--limit N]   (the store's first N lines only: a timing, a memory read; the positions check is skipped)

Wired: STANDALONE (order 0146; the trainer's hook reads ``<out>/``).
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(pathlib.Path(__file__).resolve().parent)]
import entity_facts_0109 as F  # noqa: E402
import entity_lines_0109 as L  # noqa: E402
import qfhrr_spans_0146 as S  # noqa: E402

__wiring__ = "STANDALONE"
ORDER = [f"{i:02x}" for i in range(1, 256)] + [L.HELD]


def doc_hash(doc: str) -> str:
    return hashlib.blake2b(doc.encode("utf-8"), digest_size=8).hexdigest()


def split_of(bucket: str, qid: str) -> int:
    if bucket != L.HELD:
        return 0
    return 1 if hashlib.sha256(f"0146:split:{qid}".encode()).hexdigest()[0] < "8" else 2


def first_token(offs: list, ends: list, doc: str, s: int) -> int | None:
    """The token holding character ``s``, or None when it also holds a character before ``s`` that isn't a space."""
    i = bisect.bisect_right(ends, s)
    if i >= len(offs):
        return None
    a = offs[i][0]
    return i if a >= s or doc[a:s].isspace() else None


def pass_spans(src: str, tmp: pathlib.Path, limit: int) -> dict:
    """The spans of every doc, by bucket; and arm B's pool (0146, "Amended 2026-12-25"): the items in a stated fact,
    the doc's own entity and each fact's object, counted once (a bit a QID)."""
    import numpy as np
    files = {b: open(tmp / f"{b}.jsonl", "w", encoding="utf-8") for b in ORDER}
    n = {"entities": 0, "with_a_doc": 0, "mentions": 0}
    pool = np.zeros(1 << 27, np.uint8)                   # QIDs under 134M; a bigger one grows it
    for i, raw in enumerate(open(src, encoding="utf-8")):
        if limit and i >= limit:
            break
        ent = json.loads(raw)
        n["entities"] += 1
        doc, sp, props = S.doc_spans_props(ent)
        if not doc:
            continue
        n["with_a_doc"] += 1
        n["mentions"] += len(sp)
        stated = [int(q[1:]) for _s, _e, q, k in sp if k >= 4] + [int(ent["id"][1:])]
        if len(stated) > 1:
            if max(stated) >= len(pool):
                pool = np.concatenate([pool, np.zeros(max(stated) + 1 - len(pool), np.uint8)])
            pool[stated] = 1
        h = L.key(ent["id"])
        files[h[:2]].write(json.dumps({"h": h, "id": ent["id"], "d": doc_hash(doc),
                                       "sp": [[s, e, int(q[1:]), k, pr]
                                              for (s, e, q, k), pr in zip(sp, props)]}) + "\n")
    for f in files.values():
        f.close()
    n["fact_pool"] = int(pool.sum())
    return n


def _rows(path: pathlib.Path) -> list[dict]:
    """A bucket as the shard holds it: sorted by hash (stable), an entity once."""
    rows = sorted((json.loads(x) for x in open(path, encoding="utf-8")), key=lambda r: r["h"])
    return [r for i, r in enumerate(rows) if i == 0 or r["h"] != rows[i - 1]["h"]]


def pass_positions(shard_dir: pathlib.Path, tmp: pathlib.Path, out: pathlib.Path, tk, check: bool,
                   shard_path: pathlib.Path | None = None) -> dict:
    import numpy as np
    eos = tk.token_to_id("</s>")
    shard = np.memmap(shard_path or shard_dir / "entities.u32", dtype=np.uint32, mode="r") if check else None
    names = ("pos.u32", "qid.u32", "kind.u8", "len.u8", "split.u8", "lab.u64", "prop.u8", "subj.u32")
    w = {k: open(out / f"entities.qfhrr.{k}", "wb") for k in names}
    n = {"docs": 0, "doc_differs": 0, "not_aligned": 0, "no_token_before": 0, "kept": 0, "tokens": 0}
    at = 0
    for b in ORDER:
        theirs, mine = _rows(shard_dir / "_buckets" / f"{b}.jsonl"), {r["h"]: r for r in _rows(tmp / f"{b}.jsonl")}
        for c in range(0, len(theirs), 20000):
            chunk = theirs[c:c + 20000]
            cols = {k: [] for k in names}
            for r, enc in zip(chunk, tk.encode_batch([r["doc"] for r in chunk], add_special_tokens=False)):
                ids, offs = enc.ids, enc.offsets
                if check and (not np.array_equal(shard[at:at + len(ids)], ids) or shard[at + len(ids)] != eos):
                    raise SystemExit(f"bucket {b}, {r['id']}: the shard's ids differ at {at}; the build stops")
                n["docs"] += 1
                m = mine.get(r["h"])
                if m is None or m["d"] != doc_hash(r["doc"]):
                    n["doc_differs"] += 1
                else:
                    ends = [e for _, e in offs]
                    sp = split_of(b, r["id"])
                    subj = int(r["id"][1:])
                    for s, e, q, k, pr in m["sp"]:
                        i = first_token(offs, ends, r["doc"], s)
                        if i is None:
                            n["not_aligned"] += 1
                            continue
                        if at + i == 0:
                            n["no_token_before"] += 1
                            continue
                        j = max(bisect.bisect_right(ends, e - 1), i)
                        lab = int.from_bytes(hashlib.blake2b(r["doc"][s:e].casefold().encode(), digest_size=8).digest(), "little")
                        for k2, v in zip(names, (at + i - 1, q, k, min(j - i + 1, 255), sp, lab, pr, subj)):
                            cols[k2].append(v)
                        n["kept"] += 1
                at += len(ids) + 1
            dts = (np.uint32, np.uint32, np.uint8, np.uint8, np.uint8, np.uint64, np.uint8, np.uint32)
            for k, dt in zip(names, dts):
                np.asarray(cols[k], dtype=dt).tofile(w[k])
        print(f"  bucket {b}: {n['docs']:,} docs, {n['kept']:,} mentions, {at:,} tokens", flush=True)
    for f in w.values():
        f.close()
    n["tokens"] = at
    return n


def pass_pool(out: pathlib.Path) -> dict:
    import numpy as np
    from cubbyllm.model.heads.qfhrr_codes import entity_bins
    q = np.fromfile(out / "entities.qfhrr.qid.u32", dtype=np.uint32)
    split = np.fromfile(out / "entities.qfhrr.split.u8", dtype=np.uint8)
    pool = np.unique(q)
    item = np.searchsorted(pool, q).astype(np.int32)
    item.tofile(out / "entities.qfhrr.item.i32")
    pool.tofile(out / "pool.qid.u32")
    seen = np.zeros(len(pool), np.uint8)
    seen[np.unique(item[split == 0])] = 1
    seen.tofile(out / "pool.seen.u8")
    del item
    shared = np.zeros(len(q), np.uint8)              # a dev or held-out mention whose text names several items
    lab = np.fromfile(out / "entities.qfhrr.lab.u64", dtype=np.uint64)
    read = np.unique(lab[split > 0])
    sel = np.flatnonzero(np.isin(lab, read))         # every mention of a text the read meets
    order = np.lexsort((q[sel], lab[sel]))
    ls, qs = lab[sel][order], q[sel][order]
    heads = np.r_[0, np.flatnonzero(ls[1:] != ls[:-1]) + 1]
    many = np.minimum.reduceat(qs, heads) != np.maximum.reduceat(qs, heads)
    names = ls[heads][many]
    del ls, qs, order, sel
    shared[(split > 0) & np.isin(lab, names)] = 1
    shared.tofile(out / "entities.qfhrr.shared.u8")
    del lab
    with open(out / "pool.codes.u8", "wb") as f:
        for c in range(0, len(pool), 1_000_000):
            np.stack([entity_bins(f"Q{x}") for x in pool[c:c + 1_000_000].tolist()]).tofile(f)
    os.replace(out / "entities.qfhrr.qid.u32", out / "_entities.qfhrr.qid.u32")     # the item file replaces it
    del q, split
    sq = np.fromfile(out / "entities.qfhrr.subj.u32", dtype=np.uint32)            # arm B's subject, a pool index
    subj = np.minimum(np.searchsorted(pool, sq), len(pool) - 1).astype(np.int32)
    subj[pool[subj] != sq] = -1
    subj.tofile(out / "entities.qfhrr.subj.i32")
    os.replace(out / "entities.qfhrr.subj.u32", out / "_entities.qfhrr.subj.u32")
    return {"pool": int(len(pool)), "seen": int(seen.sum()), "shared_label_mentions": int(shared.sum()),
            "subject_not_in_pool": int((subj < 0).sum())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("shard_dir")
    ap.add_argument("out")
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shard", default=None, help="the entities shard, when it isn't <shard_dir>/entities.u32")
    a = ap.parse_args(argv)
    os.environ.setdefault("RAYON_NUM_THREADS", "6")
    import psutil
    from tokenizers import Tokenizer
    me, t = psutil.Process(), time.time()
    out, shard_dir = pathlib.Path(a.out), pathlib.Path(a.shard_dir)
    tmp = out / "_spans"
    tmp.mkdir(parents=True, exist_ok=True)
    L.LABELS.update(F.labels(a.src, F.wanted(a.src)))
    print(f"{len(L.LABELS):,} labels in {time.time() - t:.0f}s; {me.memory_info().rss / 2**30:.2f} GB", flush=True)
    n = pass_spans(a.src, tmp, a.limit)
    print(f"spans {n} in {time.time() - t:.0f}s; {me.memory_info().rss / 2**30:.2f} GB", flush=True)
    if a.limit:
        return 0
    L.LABELS.clear()
    n |= pass_positions(shard_dir, tmp, out, Tokenizer.from_file(a.tokenizer), check=True,
                        shard_path=pathlib.Path(a.shard) if a.shard else None)
    n |= pass_pool(out)
    import numpy as np
    kind = np.fromfile(out / "entities.qfhrr.kind.u8", dtype=np.uint8)
    split = np.fromfile(out / "entities.qfhrr.split.u8", dtype=np.uint8)
    item = np.fromfile(out / "entities.qfhrr.item.i32", dtype=np.int32)
    on_line = (np.fromfile(out / "pool.seen.u8", dtype=np.uint8)[item] == 1) & (
        np.fromfile(out / "entities.qfhrr.shared.u8", dtype=np.uint8) == 0)
    del item
    n["line_mentions"] = {f"{sp}/{lg}": int((on_line & (split == s) & (kind % 2 == j)).sum())     # Cowork, 02:44
                          for s, sp in ((1, "dev"), (2, "held")) for j, lg in ((0, "en"), (1, "fr"))}
    meta = {"order": "0146", "item": 3, "date": time.strftime("%Y-%m-%d"), **n, "kinds": list(S.KINDS),
            "by_kind_and_split": {f"{S.KINDS[k]}/{('train', 'dev', 'held')[s]}": int(((kind == k) & (split == s)).sum())
                                  for k in range(len(S.KINDS)) for s in range(3)},
            "split_rule": "0109's tail (bucket 00) is never trained on; in it, SHA-256 of 0146:split:<QID> 0-7 dev, else held",
            "target": "T2: the seeded bins of e:<QID> (qfhrr_codes.entity_bins)",
            "props": F.ORDER, "fact_rows": int((kind >= 4).sum()), "seconds": round(time.time() - t)}
    (out / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
