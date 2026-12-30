"""validation/seeds_0156.py -- order 0156, Cowork's asks 3 and 4 (2026-12-24, 20:07), counted offline on the spent sets
(0150, 0152, 0153, 0154: 1,140 questions) and the 360, through the subject placement as frozen (`CB_PLACE_SUBJECT`).

- **Ask 3, the seed from the placed name:** `planner.normalize` strips a leading "the", "a" or "an", and the seed is
  the normalized placed name. Per placed name that loses one: what the store names by the name as placed and by the
  stripped seed (`relation_store().items`: exact, or with the punctuation folded), and whether the question's item
  is among them.
- **Ask 4, a stopped placement's seed:** every question where rule 7 stops the placement (`LAST["how"]` ends
  "+stopped"), the words beside it; and, where a read at the 0156 code holds the question (`--read`), the seat's own
  seed, the entities the first walk used (the history file beside the read), the answer and the reason.

    python validation/seeds_0156.py --out validation/logs/seeds_0156_<date>.json [--read <read.jsonl> ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), str(pathlib.Path(__file__).resolve().parent)]
from cubbyllm.local_paths import expand  # noqa: E402
from rules_0156 import SETS  # noqa: E402

__wiring__ = "STANDALONE"

SETS = {**SETS, "0156": "$CUBBY_DATASETS/benches/relation_0156/acceptance/set.jsonl"}


def folded(name: str) -> str:
    """`normalize` without its article strip: lower case, punctuation to spaces."""
    return " ".join(re.sub(r"[^\w\s]", " ", name.lower()).split())


def resolve(store, text: str, qid) -> dict:
    items = sorted(store.items(text))
    return {"items": items[:5], "n": len(items), "right": bool(qid) and qid in items}


def reads(paths: list) -> dict:
    """question text -> (read, the read's row, the first walk's entities) over the reads given."""
    out = {}
    for read in paths:
        walks = {}
        hist = pathlib.Path(read).with_suffix(".history.jsonl")
        if hist.exists():
            for line in open(hist, encoding="utf-8"):
                h = json.loads(line)
                walks.setdefault(h.get("question"), h.get("entities") or [])
        for line in open(read, encoding="utf-8"):
            d = json.loads(line)
            out.setdefault(d["text"], []).append((pathlib.Path(read).name, d, walks.get(d["text"])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--read", action="append", default=[])
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_subject as P
    from cubbyllm.reasoning.planner import normalize
    labels, store, held = labels_fn(), relation_store(), reads(a.read)
    rep, count = {"strip": [], "stopped": []}, collections.Counter()
    for name, path in SETS.items():
        for q in map(json.loads, open(expand(path), encoding="utf-8")):
            qid = q.get("qid")
            placed = P.place(q["text"], [], labels)
            count[f"{name} questions"] += 1
            for p in placed:
                seed = normalize(p[0])
                if seed != folded(p[0]):
                    count[f"{name} placed names stripped"] += 1
                    rep["strip"].append({"set": name, "id": q["id"], "text": q["text"], "placed": p[0], "seed": seed,
                                         "as_placed": resolve(store, p[0], qid), "stripped": resolve(store, seed, qid)})
            if str(P.LAST.get("how", "")).endswith("+stopped"):
                count[f"{name} stopped"] += 1
                row = {"set": name, "id": q["id"], "cls": q.get("cls"), "text": q["text"], "beside": P.LAST.get("stopped"),
                       "read": []}
                for read, d, ents in held.get(q["text"], []):
                    rec = d["rec"]
                    row["read"].append({"read": read, "seed": rec.get("seed"), "walked": ents, "answer": rec.get("answer"),
                                        "reason": rec.get("reason"), "placed": (rec.get("placed") or {}).get("how")})
                rep["stopped"].append(row)
    rep["counts"] = dict(sorted(count.items()))
    pathlib.Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in rep["counts"].items():
        print(k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
