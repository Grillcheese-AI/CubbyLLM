"""validation/rules_0156.py -- order 0156's two added rules, counted on the four spent sets before the freeze
(Cowork's rulings on the counts, 3): the subject placement alone, offline, on the real store (`labels_fn`), with no
index spans (the worlds' names are the served path's, and are offered only when nothing is placed).

- **Rule 7, the name word beside:** the questions where rule 6 places the right item and rule 7 then stops it.
- **Lower case:** each question put in lower case, placed with both rules: whole (the asked item), cut or other,
  nothing, or **a wrong item** (one placed span, and the store names it, but not as the asked item).
- And, for the record, 0153's placement (both rules off) against 0156's on the questions as asked and in lower
  case. "Off" stubs `_whole` and `_beside`; the step that drops a span placed twice still runs (0153 placed "Prince
  Nicolas, Duke of Ångermanland" twice, two runs widened to one span), so that row reads right in both columns.

The item is read from the store (`relation_store().items`: exact or with the punctuation folded): a placement is
right when its one span names the asked item.

    python validation/rules_0156.py --out validation/logs/rules_0156_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

SETS = {"0150": "$CUBBY_DATASETS/benches/loop_wrongs_0150/set.jsonl", "0152": "$CUBBY_DATASETS/benches/tier_0152/set.jsonl",
        "0153": "$CUBBY_DATASETS/benches/subject_0153/set.jsonl",
        "0154": "$CUBBY_DATASETS/benches/relation_0154/acceptance/set.jsonl"}


def judge(placed: list, qid: str, store) -> str:
    if not placed:
        return "nothing"
    if len(placed) != 1:
        return "several spans"
    items = store.items(placed[0][0])
    if qid in items:
        return "right"
    return "wrong item" if items else "no item"


def run(P, q: str, labels, rule6: bool, rule7: bool) -> list:
    whole, beside, adjacent = P._whole, P._beside, P._adjacent
    try:
        if not rule6:
            P._whole = lambda question, toks, span, *a: span     # rule 6 off: as placed
        if not rule7:
            P._beside = P._adjacent = lambda *a, **k: None
        return P.place(q, [], labels)
    finally:
        P._whole, P._beside, P._adjacent = whole, beside, adjacent


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    import os
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_subject as P
    labels, store = labels_fn(), relation_store()
    rep = {}
    for name, path in SETS.items():
        c, stopped, lower_wrong, changed, wrong = collections.Counter(), [], [], [], []
        for q in map(json.loads, open(expand(path), encoding="utf-8")):
            text, qid = q["text"], q["qid"]
            old = judge(run(P, text, labels, False, False), qid, store)
            six = judge(run(P, text, labels, True, False), qid, store)
            new_p = run(P, text, labels, True, True)
            new = judge(new_p, qid, store)
            c[f"0153: {old}"] += 1
            c[f"0156: {new}"] += 1
            if six == "right" and new == "nothing":
                stopped.append({"id": q["id"], "text": text, "beside": P.LAST.get("stopped")})
            if new == "wrong item":
                wrong.append({"id": q["id"], "text": text, "placed": [p[0] for p in new_p], "subj": q["subj"],
                              "qid": qid, "names": sorted(store.items(new_p[0][0]))[:5]})
            if old != new:
                changed.append({"id": q["id"], "text": text, "0153": old, "0156": new,
                                "placed": [p[0] for p in new_p]})
            c[f"lower case, 0153: {judge(run(P, text.lower(), labels, False, False), qid, store)}"] += 1
            low_p = run(P, text.lower(), labels, True, True)
            low = judge(low_p, qid, store)
            if judge(run(P, text.lower(), labels, True, False), qid, store) == "right" and low == "nothing":
                stopped.append({"id": q["id"], "text": text.lower(), "lower_case": True})
            if low == "right" and [p[0] for p in low_p] != [q["subj"].lower()]:
                low = "right, not the whole label"
            c[f"lower case: {low}"] += 1
            if low == "wrong item":
                lower_wrong.append({"id": q["id"], "text": text.lower(), "placed": [p[0] for p in low_p],
                                    "subj": q["subj"], "qid": qid})
        rep[name] = {"counts": dict(sorted(c.items())), "rule7_stopped_right": stopped,
                     "changed_0153_to_0156": changed, "lower_case_wrong_item": lower_wrong, "wrong_item_0156": wrong}
        print(name, dict(sorted(c.items())), "| stopped right:", len(stopped), "| changed:", len(changed),
              "| lower-case wrong:", len(lower_wrong))
    pathlib.Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
