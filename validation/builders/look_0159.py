"""Order 0159, ruling 9: the look at the present class, 10 rows of "De quoi est fait X ?" drawn as the fresh set's
builder draws the class (`fr_birth_set_0159.draw`: the store's reverse lookup on P186, the one-item rule, ruling 9's
label) with another salt than Cowork's, read once with the stage (`bench_fr_0159 --dev`). The floor on the fresh
set's 20 is twice the look's rows that reach the time check, less 4, and not under 5. The look's set is then passed
to the fresh build's `--spent`, so none of its pairs is asked again.

    python -I validation/builders/look_0159.py <out dir> --salt <salt> --spent <the eight spent sets>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fr_birth_set_0159 as F  # noqa: E402
import loop_wrongs_0150 as L  # noqa: E402
from tier_set_0155 import spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"

ROWS = 10


def look(st, salt: str, spent: set) -> list:
    n, pid, lang, asks = F.CLASSES["present"]
    rows = F.draw(st, F.made_pool(st), "present", ROWS, pid, lang, asks, salt, spent, set())
    for r in rows:
        r["id"] = r["id"].replace("present_", "look_present_")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    rows = look(L.Store(), a.salt, spent_pairs(a.spent))
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for r in rows:
        print(r["id"], r["text"], "->", r["truth"]["names"][:2])
    print(len(rows), "rows", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
