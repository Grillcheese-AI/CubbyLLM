"""validation/bench_0165.py -- order 0165's reads: its set in 0162's two arms, and the regression's reads of the sets
where the slot was seen, each with the flags of its latest read (Cowork, 2026-12-26 16:18).

Item 2 has no flag, so every read here carries it. The arms are 0162's (``served``, ``stage``), as `bench_0164`
sets them (every other stage flag unset), with no flag of 0163's or 0164's unless asked:

- ``--wiki-dates``: 0164's ``CB_WIKI_DATES`` on, its rejected log beside the read (0164's acceptance read had it, and
  0164's regression read of 0162's dev set);
- ``--worlds-agree``: 0163's ``CB_WORLDS_AGREE`` on, the check's note kept (0164's regression read of 0163's set).

A row whose ``block`` is "first" is asked on the boot store (`bench_0162.FirstAsk`). The set's hash is pinned after
it is drawn with Cowork's salt (`SET_SHA_PINNED`); ``--dev`` reads another set, its hash recorded, not checked.

    python validation/bench_0165.py --arm served|stage --set <set.jsonl> --out <read.jsonl> [--dev] [--wiki-dates]
        [--worlds-agree]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0162 as P  # noqa: E402
import bench_0164 as D  # noqa: E402
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
from event_set_0162 import KEPT  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "1455aa6352435a012dcd6f8c730fed5e95d8d5bdd4dd6b7bc0d9c79e5bef94f2"   # 0165 acceptance, Cowork's salt, 17:12


def holder(a) -> str:
    where = "/".join(pathlib.Path(a.set).parts[-3:-1])
    flags = ", ".join(f for f, on in (("CB_WIKI_DATES", a.wiki_dates), ("CB_WORLDS_AGREE", a.worlds_agree)) if on)
    return f"code-a: 0165 ({a.arm}, {where}{', ' + flags if flags else ''})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=sorted(P.ARMS))
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="another set: its hash recorded, not checked")
    ap.add_argument("--wiki-dates", action="store_true", help="0164's CB_WIKI_DATES on (as the set's latest read)")
    ap.add_argument("--worlds-agree", action="store_true", help="0163's CB_WORLDS_AGREE on (as the set's latest read)")
    a = ap.parse_args(argv)
    D.SET_SHA_PINNED = SET_SHA_PINNED
    if not a.dev and not SET_SHA_PINNED:
        raise SystemExit("the set's hash is not pinned yet: draw the set with the salt, pin it, commit, then read")
    B.SET_SHA = D.pinned(a.set, a.dev)
    if a.worlds_agree:
        B.KEEP = tuple(dict.fromkeys((*B.KEEP, "worlds_agree")))
    D.arm_env(a.arm, a.out, flag_off=not a.wiki_dates, agree=a.worlds_agree)
    R.record_time_reads()
    blocks = any(r.get("block") for r in B.check_set(a.set))
    meta = {"order": "0165", "wiki_dates": a.wiki_dates, "worlds_agree": a.worlds_agree}
    B.run(a.set, a.out, "served", before_row=P.FirstAsk() if blocks else None,
          meta_extra={"first_ask": {"undo": "reset_0162.Mark", "kept": KEPT}, **meta} if blocks else meta,
          holder=holder(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
