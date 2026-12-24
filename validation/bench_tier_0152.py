"""validation/bench_tier_0152.py -- order 0152's acceptance read: the tier set (`builders/tier_set_0152.py`, built
with Cowork's salt after the build was frozen), pinned by hash, read once on the served preset with
`CB_STATEMENT_TIME=1`. The read itself is 0150's (`bench_loop_wrongs_0150.run`, row `served`: the stack's `cubby`
preset as mounted, live Wikidata, the card's lock, the network rules); only the set's hash and the flag differ.

    python validation/bench_tier_0152.py --set <set.jsonl> --out validation/logs/tier_0152_<date>.jsonl
    python validation/tier_0152_score.py <set.jsonl> <the read>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_loop_wrongs_0150 as B  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "3cd1d998e079d4ac4a6e4afe80f273307dcabba9f37352d5b837f47433693b55"   # salt cw0152-821aaffcdeb92e24 (Cowork, 22:27)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not SET_SHA_PINNED:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    B.SET_SHA = SET_SHA_PINNED
    os.environ["CB_STATEMENT_TIME"] = "1"
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
