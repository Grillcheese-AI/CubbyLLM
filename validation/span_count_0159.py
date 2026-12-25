"""validation/span_count_0159.py -- order 0159's ruling 2c, counted before it is built (Cowork 2026-12-25 09:12): "the
question word leaves the name's span, only if it is a word the placement already reads as a frame word, and only when
the run names no item whole. Count it on the spent sets first. If a right placement is lost, or a name lands on
another item, don't build it and send me the count."

For every question of the eight spent sets, the subject placement (`place_subject.place`, with the store's label
lookup) is run as frozen in 0155, then with the rule simulated on the capitalised runs it reads: a run that begins at
the question's first word, whose first word is a frame word (`place_subject._frame()`: `slots._CAP_STOP` and
`FRAME_FR`), and that the store does not hold whole as a label, loses that word. Each question the rule touches is
listed with both placements, the items each placed name labels in the store, and whether the row's own item is
among them.

    python validation/span_count_0159.py --out validation/logs/span_count_0159_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
os.environ["CB_PLACE_SUBJECT"] = "1"

from counts_0159 import SETS  # noqa: E402
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_subject as P, slots
    labels, store = labels_fn(), relation_store()
    if labels is None or store is None:
        raise SystemExit("no store on disk: the count needs the store's label lookup")
    orig, touched = slots.NameIndex.spans, {}

    def ruled(self, question):                           # the rule, simulated on the runs the placement reads
        out = orig(self, question)
        if getattr(self, "raw", False) and out and out[0][1] == 0 and ruled.on:
            text, s, _e = out[0]
            w = text.split()
            whole = labels(text)
            if len(w) > 1 and w[0].lower() in P._frame():
                touched[question] = {"run": text, "first": w[0], "named_whole": bool(whole)}
                if not whole:
                    rest = text[len(w[0]):].lstrip()
                    s2 = question.index(rest, s + len(w[0]))
                    out[0] = (rest, s2, s2 + len(rest))
        return out
    slots.NameIndex.spans, ruled.on = ruled, False
    c, rows = collections.Counter(), []
    for set_id, path in SETS.items():
        for q in map(json.loads, open(expand(path), encoding="utf-8")):
            text = " ".join(q["text"].split())
            ruled.on = False
            before = [p[0] for p in P.place(text, [], labels)]
            how0 = P.LAST.get("how")
            ruled.on = True
            after = [p[0] for p in P.place(text, [], labels)]
            how1 = P.LAST.get("how")
            c["questions"] += 1
            if text not in touched:
                continue
            t = touched[text]
            c[f"a run from the first word, a frame word ({t['first']}): named whole {t['named_whole']}"] += 1
            if before == after:
                c["placement unchanged"] += 1
                continue
            items = {n: sorted(store.items(n)) for n in set(before) | set(after)}
            qid = q.get("qid")
            was = any(qid in items[n] for n in before)
            now = any(qid in items[n] for n in after)
            other = any(items[n] and qid not in items[n] for n in after)
            v = "right placement lost" if was and not now else "a name on another item" if other else \
                "now on the row's item" if now else "unplaced before and after"
            c[v] += 1
            rows.append({"set": set_id, "id": q["id"], "text": text, "before": before, "how_before": how0,
                         "after": after, "how_after": how1, "items": items, "qid": qid, "verdict": v, **t})
    out = {"counts": dict(c), "rows": rows}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, n in c.items():
        print(f"{n:5d}  {k}")
    for r in rows:
        print(r["set"], r["id"], repr(r["text"]), r["before"], "->", r["after"], r["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
