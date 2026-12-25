"""validation/lower7_0156.py -- order 0156, ruling 5 (reported, no line): the seventh class's questions put in lower
case, read offline through the subject placement alone on the real store: placed whole (the one span is the
label), cut or other (a span, or spans, that aren't the whole label), nothing placed. The questions as asked are
read beside, for the record.

    python validation/lower7_0156.py <set.jsonl> --out validation/logs/lower7_0156_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

__wiring__ = "STANDALONE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from cubby_serve.board.store_client import labels_fn
    from cubbyllm.reasoning import place_subject as P
    from cubbyllm.reasoning.planner import normalize
    labels = labels_fn()
    count, rows = collections.Counter(), []
    for q in map(json.loads, open(a.set, encoding="utf-8")):
        if q["cls"] not in ("frame_first", "frame_last"):
            continue
        for case, text in (("as asked", q["text"]), ("lower case", q["text"].lower())):
            p = P.place(text, [], labels)
            kind = "nothing placed" if not p else "placed whole" if [normalize(x[0]) for x in p] == [normalize(q["subj"])] \
                else "cut or other"
            count[f"{q['cls']} {case}: {kind}"] += 1
            rows.append({"id": q["id"], "case": case, "text": text, "placed": [x[0] for x in p], "how": P.LAST.get("how"),
                         "kind": kind})
    rep = {"counts": dict(sorted(count.items())), "rows": rows}
    pathlib.Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in rep["counts"].items():
        print(k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
