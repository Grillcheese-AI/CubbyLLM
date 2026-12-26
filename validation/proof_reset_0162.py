"""validation/proof_reset_0162.py -- order 0162, item 6: the undo's proofs (b) and (c) on the card, one boot an arm, as
`bench_0162` boots it (the arm's flags, a fresh chat store, under the card's lock). Spent rows of 0160's set (no
verdict): C is asked first (the fresh boot's path), then A and B; undone; the census must be the mark's (b); C asked
again must take the first path (c); asked once more without the undo, it must differ (the store holds C now); undone
and asked a third time, the first path again. The mark's and each undo's cost are measured; what each undo put back
is listed by owner and field.

    python validation/proof_reset_0162.py --arm served|stage --set <0160's set.jsonl> --out validation/logs/proof_reset_0162_<arm>_<date>.json
Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
import types

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0162 as E  # noqa: E402
import bench_fr_0159 as F  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
import reset_0162 as R  # noqa: E402

__wiring__ = "STANDALONE"

ROWS = {"C": "dob_poss_000", "A": "birthday_what_001", "B": "pob_poss_000"}


def diff(a: dict, b: dict, at: str = "") -> list:
    """Where two paths part, a few places."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b)) for d in diff(a.get(k), b.get(k), f"{at}.{k}")][:8]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{at}[{i}]")][:8]
    return [] if a == b else [f"{at}: {json.dumps(a, default=str)[:160]} | {json.dumps(b, default=str)[:160]}"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=sorted(E.ARMS))
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    import talk_modes_0118 as T
    from off_0140 import fresh_store
    from cubbyllm.card_lock import hold
    from cubby_serve import post
    rows = {json.loads(x)["id"]: json.loads(x)["text"] for x in open(a.set, encoding="utf-8") if x.strip()}
    q = {k: rows[v] for k, v in ROWS.items()}
    env = E.arm_env(a.arm)
    F.record_time_reads()
    out, log = pathlib.Path(a.out), {"arm": a.arm, "flags": env, "rows": ROWS, "questions": q}
    with hold(f"code-c: 0162 the undo's proof ({a.arm})"):
        t0 = time.perf_counter()
        brain = B.boot_served(fresh_store(str(out)) + ("--history", str(out.with_suffix(".history.jsonl"))), log=str(out))
        T.instrument(brain)
        log["boot_s"] = round(time.perf_counter() - t0, 1)
        loop = brain.ask_loop

        def ask(k):
            t = time.perf_counter()
            post._board_turn(types.SimpleNamespace(), brain, q[k], {"use_ask": True})
            rec = loop.history[-1]
            print(k, rec.get("answer"), rec.get("reason"), f"{time.perf_counter() - t:.1f}s", flush=True)
            return rec
        m = R.Mark(brain)
        log["mark_s"], log["mark_items"] = m.seconds, len(m.items)
        print(f"booted in {log['boot_s']}s; marked {len(m.items):,} things in {m.seconds}s", flush=True)
        try:
            log.update(prove(m, ask, brain))
        finally:
            m.close()
            log["adopted"] = m.adopted
    log["passed"] = all(log.get(k) for k in ("census_equal", "c_after_undo_equal", "c_without_undo_differs",
                                             "c_third_equal"))
    out.write_text(json.dumps(log, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: log.get(k) for k in ("passed", "census_equal", "c_after_undo_equal", "c_without_undo_differs",
                                           "c_third_equal", "boot_s", "mark_s", "undo_2_s")}), flush=True)
    return 0 if log["passed"] else 1


def prove(m, ask, brain) -> dict:
    """C, A, B; undo; the census; C again, C without the undo, undo, C a third time."""
    log = {}
    first = ask("C")
    ask("A"); ask("B")
    u1 = m.undo()
    c1 = R.census(brain)
    log["undo_1"] = {"seconds": u1["seconds"], "changed": dict(list(u1["changed"].items())[:40])}
    log["census_equal"] = c1 == m.census
    log["census_diff"] = [str(x) for x in ((c1 - m.census) + (m.census - c1)).most_common(20)]
    again = ask("C")
    without = ask("C")
    u2 = m.undo()
    third = ask("C")
    log["undo_2_s"] = u2["seconds"]
    P = R.path
    log["c_after_undo_equal"], log["c_after_undo_diff"] = P(again) == P(first), diff(P(first), P(again))
    log["c_without_undo_differs"], log["c_without_undo_diff"] = P(without) != P(first), diff(P(first), P(without))
    log["c_third_equal"], log["c_third_diff"] = P(third) == P(first), diff(P(first), P(third))
    log["answers"] = {"first": first.get("answer"), "again": again.get("answer"), "without": without.get("answer"),
                      "third": third.get("answer")}
    return log


if __name__ == "__main__":
    raise SystemExit(main())
