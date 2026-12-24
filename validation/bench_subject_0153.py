"""validation/bench_subject_0153.py -- order 0153's acceptance read: the subject set (`builders/subject_set_0153.py`,
built with Cowork's salt after the build is frozen), pinned by hash, read once on the served preset with
`CB_PLACE_SUBJECT=1`. The read itself is 0150's (`bench_loop_wrongs_0150.run`, row `served`: the stack's `cubby`
preset as mounted, live Wikidata, the store's folder on disk for placement, the card's lock, the network rules); only
the set's hash and the flag differ. Each turn records what the host placed and its cost (`placed`).

    python validation/bench_subject_0153.py --set <set.jsonl> --out validation/logs/subject_0153_<date>.jsonl
    python validation/subject_0153_score.py <set.jsonl> <the read>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_loop_wrongs_0150 as B  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "ac19f3220a5f44c87ed8046138e59f3645bb7bda53182bd8640652a9d2c717dc"   # salt cw0153-99f2247106d63fdc (Cowork, 12:48)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not SET_SHA_PINNED:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    B.SET_SHA = SET_SHA_PINNED
    os.environ["CB_PLACE_SUBJECT"] = "1"
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
