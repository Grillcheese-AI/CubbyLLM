"""validation/system_eval/sample_0101.py -- order 0101's fixed sample, kept for every later read on the proposer.

400 questions a set, by the smallest SHA-256 of ``0101:<set>:<question id>``:
  simpleqa, nq, webq   the question id is the row's index in 0054's file (the part of ``bench.load``'s id after the
                       colon: ``simpleqa:12`` -> ``12``), so the verdicts of 2026-11-10 compare question by question
  mintaka              Mintaka's dev split (CC BY 4.0, on the machine since 0046; the test split is left alone), by its
                       own id; each question is asked twice, in English and in its own French (``mintaka_en``,
                       ``mintaka_fr``: one id, two languages)
``write`` puts one ids file a set in the folder (``ids_<set>.txt``, one ``bench.load`` id a line, in hash order) and
``sample_0101.json`` beside them (the rule, the counts, each set's first ids). Later orders read the same files.

    python validation/system_eval/sample_0101.py --out <dir>

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"

N = 400
SETS = ("simpleqa", "nq", "webq", "mintaka")
LOADER = {"simpleqa": "simpleqa", "nq": "nq", "webq": "webq", "mintaka": "mintaka_en"}


def key(set_name: str, qid: str) -> str:
    return hashlib.sha256(f"0101:{set_name}:{qid}".encode("utf-8")).hexdigest()


def qid(row_id: str) -> str:
    """The question id in the hash: the part of the row's id after its bench prefix."""
    return row_id.split(":", 1)[1]


def pick(rows: list[dict], set_name: str, n: int = N) -> list[str]:
    """The ``n`` row ids with the smallest hash, in hash order."""
    return [r["id"] for r in sorted(rows, key=lambda r: key(set_name, qid(r["id"])))[:n]]


def ids(set_name: str, folder: str) -> set[str]:
    """A written sample, read back."""
    return {x.strip() for x in open(os.path.join(folder, f"ids_{set_name}.txt"), encoding="utf-8") if x.strip()}


def write(folder: str, n: int = N) -> dict:
    from system_eval.bench import load
    os.makedirs(folder, exist_ok=True)
    out = {"rule": "the smallest sha256('0101:<set>:<question id>'), n a set", "n": n, "sets": {}}
    for s in SETS:
        rows = load(LOADER[s])
        got = pick(rows, s, n)
        with open(os.path.join(folder, f"ids_{s}.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(got) + "\n")
        out["sets"][s] = {"of": len(rows), "picked": len(got), "first": got[:5]}
    json.dump(out, open(os.path.join(folder, "sample_0101.json"), "w", encoding="utf-8"), indent=1)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=N)
    a = ap.parse_args()
    print(json.dumps(write(a.out, a.n), indent=1))
