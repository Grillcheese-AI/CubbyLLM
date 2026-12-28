"""validation/links_0175.py -- order 0175, item 2's counts (Cowork, 2026-12-28 05:31): of the old name table's links,
how many the shared table would take if they were made again under the rule, a link is shared only when its fact's
subject is the subject item's own label. Counts only: no key, label or name is printed or written (some links came
from served turns).

How: a link's key is ``normalize("<obj> is the <rel> of <subj>")`` and its value the object item T. For every claims
record in the cache (an item S, a property P, an item value T that some link points at), the key the rule would make is
``normalize("<label T> is the <label P> of <label S>")``, with the labels the cache holds (the label batches, en and
mul, and the search hits' labels). A link is **vouched** when one such key is its own key and T is behind it.

The old table and the cache are only read: nothing in them is moved, renamed or written.

    python validation/links_0175.py --cache $CUBBY_DATA/wikidata_cache --out validation/logs/links_0175_<date>.json

Wired: STANDALONE (validation; reads the cache, writes one JSON of counts).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cubbyllm.reasoning.planner import normalize  # noqa: E402

__wiring__ = "STANDALONE"

_TARGETS: frozenset = frozenset()


def _init(targets) -> None:
    global _TARGETS
    _TARGETS = targets


def _read(paths: list[str]) -> tuple[dict, list, int]:
    """One chunk of cache files: the labels they hold, and the claims (S, P, T) whose T a link points at."""
    labels, triples, bad = {}, [], 0
    for p in paths:
        try:
            body = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            bad += 1
            continue
        if not isinstance(body, dict):
            continue
        for h in body.get("search") or ():
            if isinstance(h, dict) and h.get("id") and h.get("label"):
                labels.setdefault(h["id"], set()).add(h["label"])
        for s, ent in (body.get("entities") or {}).items():
            if not isinstance(ent, dict):
                continue
            for lang in ("en", "mul"):
                lab = ((ent.get("labels") or {}).get(lang) or {}).get("value")
                if lab:
                    labels.setdefault(s, set()).add(lab)
            for prop, sts in (ent.get("claims") or {}).items():
                for st in sts or ():
                    dv = ((st.get("mainsnak") or {}).get("datavalue") or {})
                    if dv.get("type") == "wikibase-entityid" and dv["value"].get("id") in _TARGETS:
                        triples.append((s, prop, dv["value"]["id"]))
    return labels, triples, bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    t0, cache = time.time(), pathlib.Path(a.cache)
    links = {k: set(v) for k, v in json.loads((cache / "_links.json").read_text(encoding="utf-8")).items()}
    targets = frozenset(q for v in links.values() for q in v)
    files = sorted(str(p) for p in cache.glob("*.json") if not p.name.startswith("_"))
    chunks = [files[i:i + 400] for i in range(0, len(files), 400)]
    labels, triples, bad = {}, [], 0
    with Pool(a.workers, initializer=_init, initargs=(targets,)) as pool:
        for lab, tri, b in pool.imap_unordered(_read, chunks):
            for q, ls in lab.items():
                labels.setdefault(q, set()).update(ls)
            triples += tri
            bad += b
    vouched = set()
    for s, p, t in triples:
        for lt in labels.get(t, ()):
            for lp in labels.get(p, ()):
                for ls in labels.get(s, ()):
                    k = normalize(f"{lt} is the {lp} of {ls}")
                    if t in links.get(k, ()):
                        vouched.add(k)
    mine = sum(1 for k in links if k.endswith(" of my name"))
    out = {"links": len(links), "items_behind": sum(len(v) for v in links.values()),
           "vouched": len(vouched), "not_vouched": len(links) - len(vouched),
           "of_my_name": mine, "of_my_name_vouched": sum(1 for k in vouched if k.endswith(" of my name")),
           "files_read": len(files), "files_unreadable": bad, "claims_pointing_at_a_link": len(triples),
           "items_with_a_label": len(labels),
           "served_or_public": "the file cannot tell: _links.json keeps no origin and no time",
           "workers": a.workers, "seconds": round(time.time() - t0, 1), "when": time.strftime("%Y-%m-%d %H:%M")}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    raise SystemExit(main())
