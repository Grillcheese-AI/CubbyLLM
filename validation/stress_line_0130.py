"""Order 0130 step 1's line: 0118's set A (200 of 0054's questions through `/turn`) on the served brain, with the
stress budget on (``CB_STRESS_BUDGET=1``) and the load forced to 0 and to 1 (``CB_STRESS_LOAD``), turn by turn.

  run    the served brain (0118's: cubby-stack's ``cubby`` preset and its flags, ``--web off``) on the card, in short
         resumable chunks. Each question: one warm turn (load 0, not kept: it fetches), then the two loads back to back,
         their order alternating with the question's place. Per load: the certified part's hash (0118's ``certified``),
         the verdict against the golds (0054's grader), the turn's time, and the talk seat's calls. ``--env K=V`` adds a
         flag to both loads (for example ``CB_ASK_BUDGET=6``, so the ask has a deadline to scale).
  read   the counts and times: right, unmatched (0054's wrong) and refused per load, the turns whose verdict or certified part differ
         (the kill: any), and the mean and p95 turn time per load (the line: lower under load).
  check  (``--harness`` only) the first ``--n`` questions as ``run`` turns them, without keeping them: each turn's harness
         budget (tool calls, VM runs, wall time used against its limits), so the harness line is not run on turns
         that spend none of it (Cowork, 2026-12-15).

``--harness`` (Cowork's ruling of 2026-12-15): the brain boots through the harness, bare; the records go to
``_stress_0130/harness/``, each load's turn with its budget report, and the read's line is tightened: lower under
load with the 95% interval's upper end below 0.

Records go off the repo (``validation/logs/_stress_0130/``); the read's log holds counts and times only.

  <grilly2's python> validation/stress_line_0130.py run --chunk 25 [--env CB_ASK_BUDGET=6]
  python validation/stress_line_0130.py read --out validation/logs/stress_line_0130_<date>.json
  <grilly2's python> validation/stress_line_0130.py check --harness --n 5 --env CB_ASK_BUDGET=6 --out <log>

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import statistics as st
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

OUT = ROOT / "validation" / "logs" / "_stress_0130"
LOADS = ("0", "1")
BUDGET_LINES = ("tool_calls", "vm_runs", "wall_s")


def folder(harness: bool) -> pathlib.Path:
    return OUT / "harness" if harness else OUT


def budget(brain) -> dict | None:
    """The harness's report of the turn just run: what it spent, the lines that ran out, its time, and the limits of
    the lines the stress budget scales (None with no harness)."""
    h = getattr(brain, "harness", None)
    if h is None or not h.turns:
        return None
    b = h.turns[max(h.turns)]["row"]["budget"]
    return {"spent": b.get("spent", {}), "bound": b.get("bound", []), "elapsed_s": b.get("elapsed_s"),
            "limits": {k: b.get("limits", {}).get(k) for k in BUDGET_LINES}}


def turn(brain, q: dict, load: str, n: dict) -> dict:
    import talk_modes_0118 as T
    os.environ["CB_STRESS_LOAD"] = load
    got = T.one_turn(brain, q["question"], "unset", n)
    from system_eval.grade import verdict
    got["verdict"] = verdict(got["verified"], got["answer"], q["golds"], q["bench"])
    got.pop("answer"), got.pop("reason")
    b = budget(brain)
    if b is not None:
        got["budget"] = b
    return got


def setup(env: list[str]) -> None:
    os.environ["CB_STRESS_BUDGET"] = "1"
    for kv in env:
        k, _, v = kv.partition("=")
        os.environ[k] = v


def run(chunk: int, env: list[str], harness: bool = False) -> None:
    import talk_modes_0118 as T
    setup(env)
    qs = T.rows("set_a")
    out = folder(harness)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "turns_a.jsonl"
    done = {json.loads(x)["id"] for x in open(path, encoding="utf-8")} if path.exists() else set()
    todo = [(i, q) for i, q in enumerate(qs) if q["id"] not in done][:chunk]
    if not todo:
        print(f"set a: all {len(qs)} done", flush=True)
        return
    t0 = time.perf_counter()
    brain = T.brain_served(harness=harness, log=path)
    n = T.instrument(brain)
    print(f"set a: {len(done)} done, {len(todo)} now; booted in {time.perf_counter() - t0:.0f}s", flush=True)
    with open(path, "a", encoding="utf-8") as f:
        for i, q in todo:
            warm = turn(brain, q, "0", n)
            order = LOADS if i % 2 == 0 else LOADS[::-1]
            got = {ld: turn(brain, q, ld, n) for ld in order}
            f.write(json.dumps({"id": q["id"], "bench": q["bench"], "order": list(order), "warm_s": warm["t_s"],
                                "env": sorted(env), "loads": got}) + "\n")
            f.flush()
    print(f"set a: chunk of {len(todo)} in {time.perf_counter() - t0:.0f}s", flush=True)


def paired(d: list[float], draws: int = 2000, seed: int = 130) -> dict:
    """Load 1 minus load 0, turn by turn: the mean, its 95% bootstrap interval over questions, and how many are faster."""
    import random
    rng, n = random.Random(seed), len(d)
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return {"mean_s": round(st.mean(d), 4), "median_s": round(st.median(d), 4),
            "ci95_s": [round(means[int(0.025 * draws)], 4), round(means[int(0.975 * draws) - 1], 4)],
            "faster_under_load": sum(x < 0 for x in d), "of": n}


def check(n_q: int, env: list[str], out: str) -> dict:
    """The harness's budget on set A's first ``n_q`` questions, turned as ``run`` turns them (not kept)."""
    import talk_modes_0118 as T
    setup(env)
    qs = T.rows("set_a")[:n_q]
    brain = T.brain_served(harness=True)
    n = T.instrument(brain)
    turns = []
    booted = [brain.preset_record]                        # order 0151: this check's one boot
    for i, q in enumerate(qs):
        turn(brain, q, "0", n)                                # warm, as run
        for ld in (LOADS if i % 2 == 0 else LOADS[::-1]):
            got = turn(brain, q, ld, n)
            turns.append({"id": q["id"], "load": ld, "t_s": got["t_s"], "budget": got.get("budget")})
    spent = [t for t in turns if t["budget"] and (any(t["budget"]["spent"].get(k) for k in ("tool_calls", "vm_runs"))
                                                  or "wall_s" in t["budget"]["bound"])]
    res = {"order": "0130", "step": 1, "what": "the harness line's check: does set A spend the harness's budget?",
           "date": time.strftime("%Y-%m-%d"), "env": sorted(env), "questions": len(qs), "turns": turns,
           "booted": booted, "turns_with_a_harness_report": sum(t["budget"] is not None for t in turns),
           "turns_spending_tool_calls_or_vm_runs_or_bound_by_wall": len(spent)}
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "turns"}, indent=1))
    return res


def read(out: str, harness: bool = False) -> dict:
    import served_preset as P
    rows = [json.loads(x) for x in open(folder(harness) / "turns_a.jsonl", encoding="utf-8") if x.strip()]

    def p95(v):
        v = sorted(v)
        return v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]
    res = {"order": "0130", "step": 1, "what": "the line: 0118's set A at load 0 and 1", "date": time.strftime("%Y-%m-%d"),
           "questions": len(rows), "env": sorted({e for r in rows for e in r.get("env", [])}), "loads": {},
           "booted": P.booted(folder(harness) / "turns_a.jsonl")}               # order 0151
    for ld in LOADS:
        t = [r["loads"][ld]["t_s"] for r in rows]
        v = [r["loads"][ld]["verdict"] for r in rows]
        res["loads"][ld] = {"right": v.count("right"), "unmatched": v.count("unmatched"), "refused": v.count("refused"),
                            "other": len(v) - v.count("right") - v.count("unmatched") - v.count("refused"),
                            "mean_s": round(st.mean(t), 3), "p95_s": round(p95(t), 3),
                            "talk_calls": sum(r["loads"][ld]["talk_calls"] for r in rows)}
    res["verdict_differs"] = sum(r["loads"]["0"]["verdict"] != r["loads"]["1"]["verdict"] for r in rows)
    res["certified_differs"] = sum(r["loads"]["0"]["cert"] != r["loads"]["1"]["cert"] for r in rows)
    res["kill"] = res["verdict_differs"] > 0 or res["certified_differs"] > 0
    res["paired"] = paired([r["loads"]["1"]["t_s"] - r["loads"]["0"]["t_s"] for r in rows])   # beside the line: is it noise?
    if harness:                                         # Cowork's ruling of 2026-12-15: lower beyond the noise
        res["harness"] = True
        res["line"] = (not res["kill"]) and res["paired"]["ci95_s"][1] < 0
    else:
        res["line"] = (not res["kill"]) and res["loads"]["1"]["mean_s"] < res["loads"]["0"]["mean_s"]
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("run", "read", "check"))
    ap.add_argument("--chunk", type=int, default=25)
    ap.add_argument("--n", type=int, default=5, help="check: how many of set A's questions")
    ap.add_argument("--env", action="append", default=[], help="K=V, a flag for both loads")
    ap.add_argument("--harness", action="store_true", help="boot through the harness (Cowork's ruling, 2026-12-15)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.step in ("run", "check"):
        if a.step == "check" and not (a.harness and a.out):
            ap.error("check needs --harness and --out")
        from cubbyllm.card_lock import hold
        with hold("exp_0130_line"):                     # the card's lock (order 0132): no nap starts meanwhile
            run(a.chunk, a.env, a.harness) if a.step == "run" else check(a.n, a.env, a.out)
    else:
        read(a.out, a.harness)


if __name__ == "__main__":
    main()
