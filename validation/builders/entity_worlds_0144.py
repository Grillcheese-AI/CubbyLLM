"""entity_worlds_0144 -- order 0144, step 3: a world for each of 0109's entity-line documents, and the reality spans
cut from the fiction ones (Cowork, 2026-12-26 01:49: "tag them `world: fiction` at staging", "cut it at staging").

- **Fictional:** an entity whose P31 is "fictional entity" or under it (the store's closure, 10,121 classes;
  `fiction_in_reality_0144`), found by ``who P31 <class>`` over every such class; its document is fiction, the rest
  reality. A character: the class also reaches "fictional character".
- **The order:** 0109's shard wrote the buckets ``01`` .. ``ff`` then ``00`` (the held-out tail), each sorted by
  SHA-256 of ``0109:entity:<Q-id>``, a repeat dropped (`entity_lines_0109.main`). Its kept buckets give each
  document's Q-id, and the shard's ``</s>`` give each document's start. The two must agree: their counts, and a
  sample of documents (every ``EVERY``-th and every cut one) re-encoded against the shard's tokens.
- **The cut:** each `` · reality:<Era>`` of a fiction document (its English and French lines). The span is whole
  pre-tokens (it starts at the space before the middle dot), so its tokens are dropped from the shard as they are:
  the ids left equal the cut text's own, which is checked for every cut document. Positions then move by
  `world_lines_0144.move` (order 0146's targets index this shard).

Written: ``--out`` (local, `.npz`: ``worlds``, a `uint8` a document indexing `world_lines_0144.NAMES`; ``drop``, the
cut spans as ``[start, end)`` rows of the shard) and, with ``--items``, the fictional Q-ids (local; a rerun reads it).
Counts only go to ``--log``.

    python validation/builders/entity_worlds_0144.py --buckets <0109 _buckets> --shard <entities.u32>
        --tokenizer <json> --out <entity_worlds.local.npz> [--items <fictional_items.local.txt>] [--log <json>]

Wired: STANDALONE (the 0144 staging reads ``--out``; nothing in ``cubbyllm/`` imports it).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

__wiring__ = "STANDALONE"
HERE = os.path.dirname(os.path.abspath(__file__))
HELD, EVERY = "00", 250_000
SPAN = re.compile(" \u00b7 reality:(?:Prehistory|AncientClassical|MiddleAges|EarlyModern|Modern)(?= \u00b7 |\n|$)")
HEAD, MID = '{"h": "', '", "id": "'


def order(buckets: str):
    """(document index, Q-id, raw bucket line) in the shard's order."""
    i = 0
    for b in [f"{k:02x}" for k in range(1, 256)] + [HELD]:
        rows = []
        for raw in open(os.path.join(buckets, f"{b}.jsonl"), encoding="utf-8"):
            if not raw.startswith(HEAD) or raw[71:81] != MID:
                raise ValueError(f"bucket {b}: a line not as 0109 wrote it")
            rows.append((raw[7:71], raw))
        rows.sort(key=lambda r: r[0])
        for k, (h, raw) in enumerate(rows):
            if k and h == rows[k - 1][0]:
                continue
            yield i, raw[81:raw.index('"', 81)], raw
            i += 1


def spans(doc: str, enc) -> list[tuple[int, int]] | None:
    """The token spans of the doc's reality markers, relative to its start (a span ends where the text up to its end
    ends, as tokens); None when the text up to a span's edge is not a prefix of the doc's ids, or the ids left differ
    from the cut text's (then nothing is cut: the build stops)."""
    ids = enc(doc).ids
    out = []
    for m in SPAN.finditer(doc):
        pa, pb = enc(doc[:m.start()]).ids, enc(doc[:m.end()]).ids
        if ids[:len(pa)] != pa or ids[:len(pb)] != pb or len(pb) <= len(pa):
            return None
        out.append((len(pa), len(pb)))
    left = [x for t, x in enumerate(ids) if not any(a <= t < b for a, b in out)]
    return out if left == enc(SPAN.sub("", doc)).ids else None


def heads_of(shard: str, eos: int, chunk: int = 1 << 26):
    import numpy as np
    a = np.memmap(shard, dtype=np.uint32, mode="r")
    out = [np.zeros(1, np.int64)] if len(a) else []
    for lo in range(0, len(a), chunk):
        e = np.flatnonzero(np.asarray(a[lo:lo + chunk]) == eos) + 1 + lo
        out.append(e[e < len(a)])
    return a, np.concatenate(out)


def plan(buckets: str, shard: str, items: set, tk, eos: int, every: int = EVERY) -> tuple:
    """(worlds, drop, counts, fiction Q-ids)."""
    import numpy as np
    a, heads = heads_of(shard, eos)
    enc = lambda s: tk.encode(s, add_special_tokens=False)  # noqa: E731
    worlds = np.zeros(len(heads), np.uint8)
    drop, fic, n = [], [], collections.Counter()
    for i, q, raw in order(buckets):
        if i >= len(heads):
            raise ValueError("more documents in the buckets than in the shard")
        doc = None
        if q in items:
            worlds[i] = 1
            fic.append(q)
            doc = json.loads(raw)["doc"]
            if SPAN.search(doc):
                sp = spans(doc, enc)
                if sp is None:
                    raise ValueError(f"document {i}: its reality span is not whole tokens")
                drop += [(int(heads[i]) + s, int(heads[i]) + e) for s, e in sp]
                n["fiction_with_reality"] += 1
                n["reality_spans_cut"] += len(sp)
                n["tokens_cut"] += sum(e - s for s, e in sp)
        if i % every == 0 or (doc is not None and n["checked_cut"] < 2_000 and SPAN.search(doc)):
            doc = json.loads(raw)["doc"] if doc is None else doc
            end = int(heads[i + 1]) - 1 if i + 1 < len(heads) else len(a) - 1
            same = enc(doc).ids == np.asarray(a[heads[i]:end]).tolist()
            n["checked"] += 1
            n["checked_same"] += same
            n["checked_cut"] += bool(SPAN.search(doc)) and q in items
        n["docs"] = i + 1
    if n["docs"] != len(heads) or n["checked"] != n["checked_same"]:
        raise ValueError(f"the buckets' order is not the shard's: {dict(n)}, {len(heads)} documents")
    n["fiction"] = int(worlds.sum())
    return worlds, np.asarray(drop, np.int64).reshape(-1, 2), dict(n), fic


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--buckets", required=True)
    ap.add_argument("--shard", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--items", default=None, help="the fictional Q-ids (local); read when it exists, else written")
    ap.add_argument("--held-out", type=int, default=105_689, help="the tail's entities (0109's meta)")
    ap.add_argument("--log", default=None)
    a = ap.parse_args(argv)
    sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
    import numpy as np
    from tokenizers import Tokenizer
    import fiction_in_reality_0144 as FR
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    store = os.path.normpath(value("CUBBY_WD_STORE"))
    ask = StoreClient(value("CUBBY_WDSTORE_EXE"), store).ask
    fictional = FR.fictional_classes(store + ".cues.sqlite")
    if a.items and os.path.exists(a.items):
        items = {t.strip() for t in open(a.items, encoding="utf-8") if t.strip()}
    else:
        items, capped = set(), 0
        for c in sorted(fictional):
            got = ask({"op": "who", "pid": 31, "value": c, "limit": 1_000_000}) or {}
            hits = got.get("hits", [])
            capped += len(hits) < (got.get("total") or 0)
            items.update(h[0] for h in hits)
        if capped:
            raise ValueError(f"{capped} classes gave fewer items than their total")
        if a.items:
            with open(a.items, "w", encoding="utf-8") as f:
                f.writelines(q + "\n" for q in sorted(items, key=lambda q: int(q[1:])))
    tk = Tokenizer.from_file(a.tokenizer)
    eos = tk.token_to_id("</s>")
    worlds, drop, n, fic = plan(a.buckets, a.shard, items, tk, eos)
    n["fiction_held_out"] = int(worlds[len(worlds) - a.held_out:].sum())
    gets: dict = {}

    def up(q):
        if q not in gets:
            gets[q] = ask({"op": "get", "id": q}) or {}
        return [s["value"]["entity"] for s in gets[q].get("statements", []) if s.get("pid") == 279
                and s.get("best") and isinstance(s.get("value"), dict) and "entity" in s["value"]]
    characters = FR.character_classes(up, fictional)
    typed = {}
    for i in range(0, len(fic), 1000):
        got = ask({"op": "brief", "ids": fic[i:i + 1000], "lang": "en"}) or {}
        typed.update({q: b.get("types") for q, b in got.items() if isinstance(b, dict)})
    kinds = FR.classify(typed, fictional, characters)
    n["fiction_characters"] = sum(kinds.get(q) == "character" for q in fic)
    n["fictional_items_in_the_store"] = len(items)
    np.savez(a.out, worlds=worlds, drop=drop)
    res = {"order": "0144", "what": "0109's entity lines: a world a document, the reality spans cut from fiction",
           "rule": "P31 in the store's closure under Q14897293 (fictional entity)", "classes": len(fictional), **n}
    if a.log:
        json.dump(res, open(a.log, "w", encoding="utf-8"), indent=1)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
