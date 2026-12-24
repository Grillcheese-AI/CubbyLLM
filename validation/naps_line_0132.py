"""Order 0132 step 1's line: what a nap costs a turn. 0118's set A (200 of 0054's questions through the board's turn) on
the served brain, each question asked with no nap running and with a nap busy on the card when it arrives.

  run    the served brain (0118's: cubby-stack's ``cubby`` preset, ``--web off``) on the card, in short resumable
         chunks. Each question: one warm turn (not kept: it fetches), then the two arms back to back, their order
         alternating with the question's place:
         - ``off``: the turn alone;
         - ``on``: a nap is started on its own thread and given ``--lead`` seconds to be mid-work, then the turn
           arrives: ``touch()`` (as ``handle_post`` does), then the same turn. The nap's work is the card's heaviest
           use: batched sampled decodes on the programs seat (``k`` = 32 rows, 96 tokens), set A's questions, results
           thrown away, so nothing is learned and the turn is served as if the nap were not there.
         Per arm: the turn's time, the verdict against the golds (0054's grader), the certified part's hash; for ``on``,
         how the nap ended, its steps and how long the stop took (touch to the nap's end).
  read   the counts and times: the p95 turn time per arm (the line: ``on`` at most 200 ms above ``off``), the turns
         whose verdict or certified part differ (reported), and the stops.

Records go off the repo (``validation/logs/_naps_0132/``); the read's log holds counts and times only.

  <grilly2's python> validation/naps_line_0132.py run --chunk 25
  python validation/naps_line_0132.py read --out validation/logs/naps_line_0132_<date>.json

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import statistics as st
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

OUT = ROOT / "validation" / "logs" / "_naps_0132"
ARMS = ("off", "on")
LINE_S = 0.200


def turn(brain, q: dict, n: dict) -> dict:
    import talk_modes_0118 as T
    from system_eval.grade import verdict
    got = T.one_turn(brain, q["question"], "unset", n)
    got["verdict"] = verdict(got["verified"], got["answer"], q["golds"], q["bench"])
    return {k: got[k] for k in ("t_s", "verdict", "cert")}


def busy(brain, qs: list[dict], k: int = 32):
    """The nap's work: an endless round of batched sampled decodes on the programs seat (nothing kept)."""
    from cubbyllm.reasoning.practice import seat
    sample = seat(brain.emitter, "programs").emit_samples

    def work():
        i = 0
        while True:
            q = qs[i % len(qs)]["question"]
            yield lambda q=q: sample(q, k, max_new_tokens=96)
            i += 1
    return work


def nap_turn(brain, napper, q: dict, n: dict, lead: float) -> dict:
    th = threading.Thread(target=napper.nap, daemon=True)
    th.start()
    time.sleep(lead)
    busy_now = napper.napping
    touched = time.time()
    napper.touch()
    got = turn(brain, q, n)
    th.join(60)
    last = napper.log[-1] if napper.log and napper.log[-1].get("kind") == "nap" else {}
    return dict(got, nap={"busy": busy_now, "ended": last.get("ended"), "steps": last.get("steps"),
                          "stop_s": round(last["end"] - touched, 4) if "end" in last else None})


def run(chunk: int, lead: float) -> None:
    import talk_modes_0118 as T
    from cubbyllm.reasoning import naps
    os.environ.pop("CB_ASK_MEMORY_WRITE", None)            # nothing learned while measuring
    qs = T.rows("set_a")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "turns_a.jsonl"
    done = {json.loads(x)["id"] for x in open(path, encoding="utf-8")} if path.exists() else set()
    todo = [(i, q) for i, q in enumerate(qs) if q["id"] not in done][:chunk]
    if not todo:
        print(f"set a: all {len(qs)} done", flush=True)
        return
    t0 = time.perf_counter()
    brain = T.brain_served(log=path)
    n = T.instrument(brain)
    napper = naps.Napper(work=busy(brain, qs), idle=0.0, lock=OUT / "card.lock")   # its own lock: main() holds the card's
    print(f"set a: {len(done)} done, {len(todo)} now; booted in {time.perf_counter() - t0:.0f}s", flush=True)
    with open(path, "a", encoding="utf-8") as f:
        for i, q in todo:
            turn(brain, q, n)                                # warm: fetches, not kept
            order = ARMS if i % 2 == 0 else ARMS[::-1]
            got = {a: (turn(brain, q, n) if a == "off" else nap_turn(brain, napper, q, n, lead)) for a in order}
            f.write(json.dumps({"id": q["id"], "bench": q["bench"], "order": list(order), "lead_s": lead,
                                "arms": got}) + "\n")
            f.flush()
    print(f"set a: chunk of {len(todo)} in {time.perf_counter() - t0:.0f}s", flush=True)


def p95(v: list[float]) -> float:
    v = sorted(v)
    return v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]


def read(out: str) -> dict:
    import served_preset as P
    rows = [json.loads(x) for x in open(OUT / "turns_a.jsonl", encoding="utf-8") if x.strip()]
    res = {"order": "0132", "step": 1, "what": "a nap's cost to a turn: 0118's set A with no nap and with a busy one",
           "date": time.strftime("%Y-%m-%d"), "questions": len(rows), "arms": {},
           "booted": P.booted(OUT / "turns_a.jsonl")}                                    # order 0151
    for a in ARMS:
        t = [r["arms"][a]["t_s"] for r in rows]
        v = [r["arms"][a]["verdict"] for r in rows]
        res["arms"][a] = {"mean_s": round(st.mean(t), 3), "p95_s": round(p95(t), 3), "right": v.count("right"),
                          "unmatched": v.count("unmatched"), "refused": v.count("refused")}
    naps_ = [r["arms"]["on"]["nap"] for r in rows]
    res["naps"] = {"busy_when_the_turn_came": sum(bool(x["busy"]) for x in naps_),
                   "ended": {e: sum(x["ended"] == e for x in naps_) for e in sorted({x["ended"] for x in naps_}, key=str)},
                   "stop_s_p95": p95([x["stop_s"] for x in naps_ if x["stop_s"] is not None] or [0.0])}
    res["verdict_differs"] = sum(r["arms"]["off"]["verdict"] != r["arms"]["on"]["verdict"] for r in rows)
    res["certified_differs"] = sum(r["arms"]["off"]["cert"] != r["arms"]["on"]["cert"] for r in rows)
    res["p95_rise_s"] = round(res["arms"]["on"]["p95_s"] - res["arms"]["off"]["p95_s"], 3)
    res["line"] = res["p95_rise_s"] <= LINE_S
    res["kill"] = not res["line"]
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("run", "read"))
    ap.add_argument("--chunk", type=int, default=25)
    ap.add_argument("--lead", type=float, default=1.0, help="seconds the nap works before the turn arrives")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.step == "run":
        from cubbyllm.card_lock import hold
        with hold("exp_0132_naps_line"):                # the card's shared lock; this run's own napper takes its own
            run(a.chunk, a.lead)
    else:
        read(a.out)


if __name__ == "__main__":
    main()
