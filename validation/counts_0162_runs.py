"""validation/counts_0162_runs.py -- order 0162, item 4's count (Cowork, 2026-12-25 21:46: "a counts read of the rows
it can touch is enough; name them"), offline: the served arm's slot index built as the server builds it at boot
(`cubby_serve.build.slot_index` over the fact store, `load_sample(2000, seed=0)`, and the wiki world: a snapshot,
not grown by a read), and each question of a set sliced into spans with ``CB_FIRST_ASK`` off and on (no subject
placement: the served arm). A row item 4 touches is one whose spans differ; the possessive (item 2) is counted apart,
as the spans differ by it alone.

    python validation/counts_0162_runs.py <set.jsonl> [<set.jsonl> ...] --out validation/logs/counts_0162_runs_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

__wiring__ = "STANDALONE"


def served_index():
    from cubby_serve.build import slot_index
    from cubbyllm.brain import FactStore
    from cubbyllm.worlds.fact_pool import V4_TABLE, load_sample
    from cubbyllm.worlds.fast_words import FastWordEncoder
    from cubbyllm.worlds.wikikg import wiki_world
    store = load_sample(2000, seed=0)[4]
    facts = FactStore(store, enc=FastWordEncoder.from_npz(str(V4_TABLE)), name="facts")
    return slot_index(facts, wiki_world(path=None))


def spans(idx, q: str, on: bool) -> list:
    os.environ["CB_FIRST_ASK"] = "1" if on else "0"
    return [t for t, _, _ in idx.spans(q)]


def strip_poss(texts: list) -> list:
    return [t[:-2] if t.endswith(("'s", "\u2019s")) else t[:-1] if t.endswith("s'") else t for t in texts]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ.pop("CB_PLACE_SUBJECT", None)
    idx = served_index()
    out = {"index_names": len(idx), "sets": {}}
    for path in a.sets:
        rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
        run, poss, by = [], [], collections.Counter()
        for r in rows:
            off, on = spans(idx, r["text"], False), spans(idx, r["text"], True)
            if off == on:
                continue
            row = {"id": r["id"], "cls": r.get("cls"), "text": r["text"], "off": off, "on": on}
            if strip_poss(off) == on:
                poss.append(row); by[(r.get("cls"), "possessive")] += 1
            else:
                run.append(row); by[(r.get("cls"), "run over a shorter name")] += 1
        name = "/".join(pathlib.Path(path).parts[-3:])     # the set by its folder, never a drive path
        out["sets"][name] = {"rows": len(rows), "item 4 (run)": run, "item 2 (possessive alone)": poss,
                             "by class": {f"{c} | {k}": n for (c, k), n in sorted(by.items(), key=str)}}
        print(name, len(rows), "rows:", len(run), "touched by item 4,", len(poss), "by the possessive alone")
        for k, n in out["sets"][name]["by class"].items():
            print(f"  {k}: {n}")
    os.environ.pop("CB_FIRST_ASK", None)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
