"""Order 0130 step 1's cold read (Cowork, 2026-12-14): 0118's set A at stress load 0 and at load 1, each load an arm of
its own whose Wikidata cache starts empty, so the ask's deadline (``CB_ASK_BUDGET``, cut by the load) gates real calls.
A read beside the step's line, not a new line.

  run    the served brain (0118's, ``--web off``) on the card, in resumable chunks. The arms take chunks in turn (the one
         with fewer questions done goes next), so the network's drift falls on both. Each arm's cache is its own folder
         (``_stress_0130/cold/cache_<load>``), empty at its first chunk and kept between its chunks; the shared cache is
         not touched. One turn a question, no warm turn. Per turn: what ``stress_line_0130.turn`` keeps, plus the Wikidata
         calls made and the calls the deadline held back.
  read   per load: right, unmatched (0054's wrong) and refused, mean and p95 turn time, calls made and held, the turns
         the deadline cut; across loads, question by question: verdicts that differ, and wrong answers at one load that
         the other refused or got right.

  <python> validation/stress_cold_0130.py run --chunk 25 --env CB_ASK_BUDGET=6 --env CB_ASK_MEMORY=1
  python validation/stress_cold_0130.py read --out validation/logs/stress_cold_0130_<date>.json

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

import stress_line_0130 as L  # noqa: E402

__wiring__ = "STANDALONE"

COLD = L.OUT / "cold"


def done(load: str) -> set:
    p = COLD / f"turns_{load}.jsonl"
    return {json.loads(x)["id"] for x in open(p, encoding="utf-8") if x.strip()} if p.exists() else set()


def next_arm(n_done: dict) -> str:
    """The arm with fewer questions done goes next; a tie goes to load 0."""
    return min(L.LOADS, key=lambda ld: (n_done[ld], ld))


def cold_sources(cache: pathlib.Path) -> list:
    """Every ``WikidataSource`` made from now on that does not name its cache gets ``cache``; the list holds them."""
    from cubbyllm.sources import wikidata as W
    made, inner = [], W.WikidataSource.__init__

    def init(self, *a, **k):
        if not a and "cache_dir" not in k:
            k["cache_dir"] = cache
        inner(self, *a, **k)
        made.append(self)
    W.WikidataSource.__init__ = init
    return made


def held_counter() -> dict:
    """Counts the calls the ask's deadline held back (``wikidata._over_budget`` true)."""
    from cubbyllm.sources import wikidata as W
    n, inner = {"held": 0}, W._over_budget

    def over():
        got = inner()
        n["held"] += bool(got)
        return got
    W._over_budget = over
    return n


def run(chunk: int, env: list[str]) -> None:
    import talk_modes_0118 as T
    os.environ["CB_STRESS_BUDGET"] = "1"
    for kv in env:
        k, _, v = kv.partition("=")
        os.environ[k] = v
    qs = T.rows("set_a")
    COLD.mkdir(parents=True, exist_ok=True)
    have = {ld: done(ld) for ld in L.LOADS}
    if all(len(have[ld]) >= len(qs) for ld in L.LOADS):
        print(f"cold: all {len(qs)} done at both loads", flush=True)
        return
    ld = next_arm({k: len(v) for k, v in have.items()})
    todo = [q for q in qs if q["id"] not in have[ld]][:chunk]
    cache = COLD / f"cache_{ld}"
    cache.mkdir(parents=True, exist_ok=True)
    made, held = cold_sources(cache), held_counter()
    t0 = time.perf_counter()
    brain = T.brain_served(log=COLD / f"turns_{ld}.jsonl")
    n = T.instrument(brain)
    print(f"cold load {ld}: {len(have[ld])} done, {len(todo)} now; {len(made)} source(s) on the arm's cache; "
          f"booted in {time.perf_counter() - t0:.0f}s", flush=True)
    with open(COLD / f"turns_{ld}.jsonl", "a", encoding="utf-8") as f:
        for q in todo:
            c0, h0 = sum(s.calls for s in made), held["held"]
            got = L.turn(brain, q, ld, n)
            f.write(json.dumps({"id": q["id"], "bench": q["bench"], "load": ld, "env": sorted(env),
                                "calls": sum(s.calls for s in made) - c0, "held": held["held"] - h0, **got}) + "\n")
            f.flush()
    print(f"cold load {ld}: chunk of {len(todo)} in {time.perf_counter() - t0:.0f}s", flush=True)


def read(out: str) -> dict:
    import served_preset as P
    arms = {ld: {json.loads(x)["id"]: json.loads(x) for x in open(COLD / f"turns_{ld}.jsonl", encoding="utf-8")
                 if x.strip()} for ld in L.LOADS}
    both = sorted(set(arms["0"]) & set(arms["1"]))
    res = {"order": "0130", "step": 1, "what": "the cold read: set A at load 0 and 1, each arm's Wikidata cache empty "
           "at its start", "date": time.strftime("%Y-%m-%d"), "questions": len(both),
           "env": sorted({e for a in arms.values() for r in a.values() for e in r.get("env", [])}), "loads": {},
           "booted": {ld: P.booted(COLD / f"turns_{ld}.jsonl") for ld in L.LOADS}}          # order 0151
    for ld in L.LOADS:
        rows = [arms[ld][i] for i in both]
        t, v = [r["t_s"] for r in rows], [r["verdict"] for r in rows]
        res["loads"][ld] = {"right": v.count("right"), "unmatched": v.count("unmatched"), "refused": v.count("refused"),
                            "mean_s": round(st.mean(t), 3), "p95_s": round(sorted(t)[min(len(t) - 1, int(round(0.95 * (len(t) - 1))))], 3),
                            "calls": sum(r["calls"] for r in rows), "held": sum(r["held"] for r in rows),
                            "turns_cut": sum(r["held"] > 0 for r in rows)}
    pairs = [(arms["0"][i]["verdict"], arms["1"][i]["verdict"]) for i in both]
    res["verdict_differs"] = sum(a != b for a, b in pairs)
    res["wrong_only_at"] = {"0": sum(a == "unmatched" != b for a, b in pairs), "1": sum(b == "unmatched" != a for a, b in pairs)}
    res["right_only_at"] = {"0": sum(a == "right" != b for a, b in pairs), "1": sum(b == "right" != a for a, b in pairs)}
    res["paired"] = L.paired([arms["1"][i]["t_s"] - arms["0"][i]["t_s"] for i in both])
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("run", "read"))
    ap.add_argument("--chunk", type=int, default=25)
    ap.add_argument("--env", action="append", default=[], help="K=V, a flag for both loads")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.step == "run":
        from cubbyllm.card_lock import hold
        with hold("exp_0130_cold"):                     # the card's lock (order 0132): no nap starts meanwhile
            run(a.chunk, a.env)
    else:
        read(a.out)


if __name__ == "__main__":
    main()
