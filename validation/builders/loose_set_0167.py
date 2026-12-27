"""validation/builders/loose_set_0167.py -- order 0167's sets: each of the 75 loose values of the count
(`count_0167`), asked for that date in 0162's wordings, a first ask (as 0164's sets: `worlds_set_0163.draw`).

- **Which values** (Cowork, 21:14, Q5): ``--which spent`` takes the 37 values whose subject a set already holds (the dev
  read whose counts set the floors); ``--which fresh`` takes the 38 others (the acceptance reads every fresh value
  once, since the classes are too small to split).
- **One row per value**, not per subject. A subject with two loose values (a birth and a death) is asked twice, once
  for each date. This is not 0163's draw, which takes a subject once.
- **The class** is the count's: ``approximate``, ``glued_day``, ``glued_month``, ``alternatives``, ``uncertain_digit``,
  ``no_date``. The row keeps the value as the wiki wrote it (``wiki``), what its form gives (``gives``, the count's),
  and the store's holding (``store``: one, several, none).
- **The store's values:** where the store holds the subject under one item (``qid``), ``store_dates`` lists that
  item's dates at their own precision, as the count read them (ISO prefixes: "1535", "1220-10-14"). They are the
  truth the scorer reads at the answer's precision. ``held`` (0159's) lists only the days. Otherwise there is no item
  and no truth, and the row takes only the wordings with one form, as 0164's ``rejected_alone``.
- **The order** of the rows: the classes in the count's order, each in the salted order of its values.

    python validation/builders/loose_set_0167.py <count_0167.json> <out dir> --which spent|fresh --salt S

Wired: STANDALONE (validation).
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

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import fr_birth_set_0159 as F  # noqa: E402
import worlds_set_0163 as W  # noqa: E402
from tier_set_0155 import order  # noqa: E402

__wiring__ = "STANDALONE"

CLASSES = {"approximate": "approximate", "glued day": "glued_day", "glued month": "glued_month",
           "alternatives and ranges": "alternatives", "uncertain digit": "uncertain_digit", "no date": "no_date"}
ORDER = "approximate, glued_day, glued_month, alternatives, uncertain_digit, no_date; each a first ask"


def pool(count: dict, which: str) -> list:
    """The count's values of the kind asked (spent or fresh), as `W.draw` reads a row."""
    out = []
    for v in count["every value"]:
        if v["spent"] != (which == "spent"):
            continue
        items = v["store items"]
        out.append({"pid": v["pid"], "subject": v["subject"], "qid": items[0] if len(items) == 1 else None,
                    "wiki": v["value"], "outcome": CLASSES[v["class"]], "gives": v["gives"],
                    "store_dates": v["store dates"][items[0]] if len(items) == 1 else [],
                    "store": "none" if not items else "one" if len(items) == 1 else "several"})
    return out


def build(st, rows: list, salt: str) -> list:
    out, words = [], W.WORDINGS.__getitem__
    for name in CLASSES.values():
        mine = sorted((r for r in rows if r["outcome"] == name), key=lambda r: order(salt, name, f"{r['subject']}|{r['pid']}"))
        got = []
        for r in mine:                                   # one row per value: `draw` alone takes a subject once
            one = W.draw(st, [r], name, 1, salt, set(), set(), words, False, ordered=True)
            if not one:
                print(f"  no wording for {r['subject']} ({r['pid']}): left out", flush=True)
                continue
            got.append({**one[0], "id": f"{name}_{len(got):03d}", "gives": r["gives"], "store": r["store"],
                        "store_dates": r["store_dates"]})
        out += got
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("count")
    ap.add_argument("out")
    ap.add_argument("--which", required=True, choices=("spent", "fresh"))
    ap.add_argument("--salt", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    count = json.load(open(a.count, encoding="utf-8"))
    st = F.L.Store()
    rows = build(st, pool(count, a.which), a.salt)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    meta = {"order": "0167", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "which": a.which, "salt": a.salt,
            "set_sha256": sha, "count_sha256": hashlib.sha256(pathlib.Path(a.count).read_bytes()).hexdigest(),
            "classes": dict(collections.Counter(r["cls"] for r in rows)),
            "store": dict(collections.Counter(r["store"] for r in rows)),
            "wordings": dict(collections.Counter(r["wording_class"] for r in rows)), "row_order": ORDER}
    (pathlib.Path(a.out) / "set.meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(len(rows), "questions", meta["classes"], p, "sha256", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
