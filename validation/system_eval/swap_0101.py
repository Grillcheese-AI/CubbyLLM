"""validation/system_eval/swap_0101.py -- order 0101 step 8: the programs seat on 0109's entity base, beside today's.

  ids        the preflight's 200: the first 50 of each sample of step 1 (SimpleQA, NQ, WebQuestions) and of Mintaka's
             English (step 2), in the samples' own order (the smallest hashes first)
  prompts    the seat's prompts for those ids, from an arm's records (``run_c.py``'s ``prompt``: what the host handed
             the seat; a question the host answered or refused before the seat has none, on either base)
  preflight  each base's programs for those prompts, read the way the host reads a program
             (``cubbyllm.reasoning.emitted.emitted_plan``: a seed and its hops, or nothing): if the entity base
             writes a plan for fewer than half as many as today's, "the pairing does not hold" and the arm stops
  moved      two arms' records on the same ids: the ids that go from no plan to a plan, and back, set by set

The bases are named, with their hashes, in every record of the arm (``run_c.py --note``) and in this script's output.

    python validation/system_eval/swap_0101.py ids --sample <sample dir> --out <ids file>
    python validation/system_eval/swap_0101.py prompts --records <arm dir> --ids <ids file> --out <prompts.jsonl>
    python validation/system_eval/swap_0101.py preflight --prompts P --today <programs> --entity <programs>
    python validation/system_eval/swap_0101.py moved --a <arm dir> --b <arm dir>

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"

PREFLIGHT = (("simpleqa", 50), ("nq", 50), ("webq", 50), ("mintaka", 50))
PLAN_STEPS = ("host_refused", "walk_failed", "fact_missing", "namesake_asked", "spoken")   # a plan was written


def preflight_ids(sample: str) -> list[str]:
    out = []
    for name, n in PREFLIGHT:
        out += [x.strip() for x in open(os.path.join(sample, f"ids_{name}.txt"), encoding="utf-8") if x.strip()][:n]
    return out


def records(arm_dir: str) -> dict:
    out = {}
    for p in sorted(glob.glob(os.path.join(arm_dir, "c_*.jsonl"))):
        for r in map(json.loads, open(p, encoding="utf-8")):
            out[(r["bench"], r["id"])] = r
    return out


def prompts_for(recs: dict, ids: list[str]) -> tuple[list[dict], int]:
    """([{prompt, max_new, id}], how many of the ids reached no seat), the English record for a Mintaka id."""
    want, out, none = set(ids), [], 0
    for (bench, i), r in recs.items():
        if i not in want or bench == "mintaka_fr":
            continue
        if r.get("prompt"):
            out.append({"prompt": r["prompt"], "max_new": 300, "id": i})
        else:
            none += 1
    return out, none


def planned(programs: dict, prompts: list[dict]) -> int:
    from cubbyllm.reasoning.emitted import emitted_plan
    from cubbyllm.reasoning.planner import normalize                 # as the host reads it (ask.py)
    return sum(1 for p in prompts if emitted_plan(programs.get(p["prompt"]) or "", normalize) is not None)


def load_programs(path: str) -> dict:
    return {r["prompt"]: r["program"] for r in map(json.loads, open(path, encoding="utf-8")) if r}


def preflight(prompts: list[dict], today: dict, entity: dict) -> dict:
    a, b = planned(today, prompts), planned(entity, prompts)
    missing = sum(1 for p in prompts if p["prompt"] not in today or p["prompt"] not in entity)
    return {"prompts": len(prompts), "missing_programs": missing, "plan_today": a, "plan_entity": b,
            "same_program": sum(1 for p in prompts if today.get(p["prompt"]) == entity.get(p["prompt"])),
            "verdict": "the pairing does not hold" if b * 2 < a else "the pairing holds: the arm runs"}


def moved(a: dict, b: dict) -> dict:
    from system_eval.read_0101 import step
    out = collections.defaultdict(lambda: {"to_plan": [], "to_no_plan": [], "same": 0})
    for key, ra in a.items():
        rb = b.get(key)
        if rb is None:
            continue
        pa, pb = step(ra) in PLAN_STEPS, step(rb) in PLAN_STEPS
        o = out[key[0]]
        if pb and not pa:
            o["to_plan"].append(key[1])
        elif pa and not pb:
            o["to_no_plan"].append(key[1])
        else:
            o["same"] += 1
    return {k: {**v, "n_to_plan": len(v["to_plan"]), "n_to_no_plan": len(v["to_no_plan"])} for k, v in out.items()}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("ids", "prompts", "preflight", "moved"))
    ap.add_argument("--sample")
    ap.add_argument("--records")
    ap.add_argument("--ids")
    ap.add_argument("--prompts")
    ap.add_argument("--today")
    ap.add_argument("--entity")
    ap.add_argument("--a")
    ap.add_argument("--b")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.step == "ids":
        ids = preflight_ids(a.sample)
        open(a.out, "w", encoding="utf-8").write("\n".join(ids) + "\n")
        res = {"ids": len(ids)}
    elif a.step == "prompts":
        ids = [x.strip() for x in open(a.ids, encoding="utf-8") if x.strip()]
        ps, none = prompts_for(records(a.records), ids)
        with open(a.out, "w", encoding="utf-8") as f:
            for p in ps:
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
        res = {"ids": len(ids), "prompts": len(ps), "no_seat": none}
    elif a.step == "preflight":
        ps = [json.loads(x) for x in open(a.prompts, encoding="utf-8") if x.strip()]
        res = preflight(ps, load_programs(a.today), load_programs(a.entity))
    else:
        res = moved(records(a.a), records(a.b))
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
