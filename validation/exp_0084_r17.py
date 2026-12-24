# Order 0084 is closed, killed (2026-12-24): cubbyllm.reasoning.seat_retry (CB_SEAT_RETRY) left the code; 13ccddc1 is the last commit that has it (and this script's test, tests/validation/test_exp_0084_r17.py), so run it there.
"""exp_0084_r17 -- order 0084's held-split bench: the gen-3 held split (seed 7, 600), the 450M programs seat as 0081's
arm A read it (``CB_EMIT_TRIE=off``), and on every refusal the seat may try again under each ``CB_SEAT_RETRY`` arm.

Each question: the seat's greedy plan, disposed of once by the gate 0081's bench used (``learn_and_answer`` over the
wiki world and the encyclopedia's facts, no source to fetch from, the resident VM). That is arm ``off``. Greedy is
deterministic, so ``sample`` and ``feedback`` start from the same first plan and walk, and differ only in their tries
after a refusal they may retry (`cubbyllm.reasoning.seat_retry`: K, the sampling settings and the feedback lines are
fixed there). Each arm's time is the first plan's plus its own tries.

The read (pre-registered in the order): spoken, right, wrong and refused by reason per arm; the answers by try; the
median and p95 time per question and per refused question; new wrong answers against ``off``; +30 right for the gate,
+12 (2 points) for the kill, the median time at most 1.5x ``off``'s.

  <grilly2's python> validation/exp_0084_r17.py --cubby450m <export> --emitter-adapter <dir> [--seed 7 --n 600]
      -> validation/logs/exp_0084_r17_s<seed>_<date>.json
  python validation/exp_0084_r17.py --read validation/logs/exp_0084_r17_s7_<date>.json

Wired: STANDALONE (order 0084's bench).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import pathlib
import random
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOGS = ROOT / "validation" / "logs"
for p in (ROOT, ROOT / "standin", ROOT / "standin" / "data", ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

__wiring__ = "STANDALONE"

ARMS = ("off", "sample", "feedback")
TAU_VM = {1: 1.0, 2: 0.4736328125, 3: 0.22021484375}
GATE_RIGHT, KILL_RIGHT, TIME_X = 30, 12, 1.5


def verdict(lr, gold, rels, seed, match) -> dict:
    res = lr.result
    return {"plan": rels, "seed": seed, "verified": bool(res.verified), "answer": res.answer if res.verified else None,
            "final": match(res.answer, gold) if res.verified else (res.reason or "failed"),
            "trace": [h.fact for h in res.trace] if res.verified else []}


def one(q: str, gold: str, first, propose, dispose, match, arms=ARMS) -> dict:
    """One question under each arm. ``first(q) -> {plan, seed, refused?, ...}`` (the seat's greedy plan); ``propose(arm,
    rels, reason) -> raws`` (the arm's tries); ``dispose(rels, seed) -> (certified, reason, lr)``; ``match(answer,
    gold) -> correct | near | WRONG``."""
    from cubbyllm.reasoning import seat_retry as SR
    t0 = time.perf_counter()
    e = first(q)
    row = {"q": q, "gold": gold, "first": {k: e.get(k) for k in ("plan", "seed", "unheld", "ms", "why")}, "arms": {}}
    if not (e.get("plan") and e.get("seed")):
        s = round(time.perf_counter() - t0, 3)
        row["arms"] = {arm: {"planned": False, "verified": False, "final": e.get("refused") or "no_plan", "s": s,
                             "try": None, "tries": []} for arm in arms}
        return row
    ok, why, lr = dispose(e["plan"], e["seed"])
    base = {"planned": True, **verdict(lr, gold, e["plan"], e["seed"], match), "try": 0 if ok else None, "tries": []}
    s0 = time.perf_counter() - t0
    for arm in arms:
        if arm == "off" or ok or not SR.retryable(why):
            row["arms"][arm] = {**base, "s": round(s0, 3)}
            continue
        t, log, out = time.perf_counter(), [], dict(base)
        try:
            raws = propose(arm, e["plan"], why)
        except Exception as ex:                          # noqa: BLE001 -- the proposer failed: the refusal stands
            raws, out["error"] = [], str(ex)[:160]
        won = SR.first_certified(raws, (e["plan"], e["seed"]), dispose, log)
        if won is not None:
            i, r, sd, got = won
            out.update(verdict(got, gold, r, sd, match), **{"try": i})
        out.update(tries=log, s=round(s0 + time.perf_counter() - t, 3), retried=True)
        row["arms"][arm] = out
    return row


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def read(rows, arms=ARMS) -> dict:
    """The pre-registered numbers and lines from the bench's rows."""
    out = {}
    for arm in arms:
        c = collections.Counter()
        by_try = collections.Counter()
        for x in rows:
            e = x["arms"][arm]
            if not e["planned"]:
                c[f"refused:{e['final']}"] += 1
            elif e["verified"]:
                c["spoken"] += 1; c[e["final"]] += 1; by_try[e["try"]] += 1
            else:
                c[f"refused:{e['final']}"] += 1
        s = [x["arms"][arm]["s"] for x in rows]
        s_ref = [x["arms"][arm]["s"] for x in rows if not x["arms"]["off"]["verified"]]
        new_wrong = [x["q"] for x in rows if x["arms"][arm].get("final") == "WRONG" and x["arms"]["off"].get("final") != "WRONG"]
        changed = [{"q": x["q"], "gold": x["gold"], "off": x["arms"]["off"].get("answer"), arm: x["arms"][arm].get("answer"),
                    "final": x["arms"][arm]["final"], "plan": x["arms"][arm].get("plan"), "try": x["arms"][arm].get("try")}
                   for x in rows if x["arms"][arm].get("answer") != x["arms"]["off"].get("answer")]
        out[arm] = {"counts": dict(sorted(c.items())), "right": c["correct"], "wrong": c["WRONG"],
                    "by_try": {str(k): v for k, v in sorted(by_try.items())}, "new_wrong": new_wrong,
                    "changed": changed, "s_median": statistics.median(s) if s else None, "s_p95": pct(s, 0.95),
                    "s_refused_median": statistics.median(s_ref) if s_ref else None, "s_refused_p95": pct(s_ref, 0.95)}
    off = out["off"]
    for arm in arms[1:]:
        o = out[arm]
        o["right_gain"] = o["right"] - off["right"]
        o["time_x"] = round(o["s_median"] / off["s_median"], 3) if off["s_median"] else None
        o["gate"] = {"no_new_wrong": not o["new_wrong"], "right_gain_30": o["right_gain"] >= GATE_RIGHT,
                     "time_1_5x": o["time_x"] is not None and o["time_x"] <= TIME_X}
    retry = [a for a in arms[1:]]
    out["kill"] = any(out[a]["new_wrong"] for a in retry) or all(out[a]["right_gain"] < KILL_RIGHT for a in retry)
    out["met"] = (not out["kill"]) and any(all(out[a]["gate"].values()) for a in retry)
    return out


def setup(a):
    """The store, the gate's pieces and the rows, as 0081's bench built them; the seat."""
    from cubbyllm.worlds import wikikg as wk
    from cubbyllm.reasoning.plan_verify import StoreRelations
    from sft.build_gen3 import NullSource
    from cubbyllm.sources.wikidata import PropertyAliases
    from cubbyllm.local_paths import data_dir
    held = [json.loads(l) for l in open(a.gen3 or data_dir("gen3_free_text.jsonl"), encoding="utf-8")]
    held = [r for r in held if r["task"] == "plan" and r["split"] == "held"]
    rows = random.Random(a.seed).sample(held, min(a.n, len(held)))
    wk.ensure_data(("triplets",))
    world = wk.wiki_world(); known = StoreRelations(world.index._seen)
    enc = pathlib.Path(a.encyclopedia)
    if enc.is_file():
        for r in json.loads(enc.read_text(encoding="utf-8"))["facts"]:
            fact = f"{r['obj']} is the {r['rel']} of {r['entity']}"
            if fact not in world:
                known.declare(r["rel"]); world.index.declare_relation(r["rel"]); world.add(fact); known.add(fact)
    import exp_0081_seat as seat81
    seat = seat81.build_seat(a.cubby450m, a.emitter_adapter, a.tokenizer, [world], known)
    return rows, world, known, NullSource(PropertyAliases()), seat


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--read", default=None, help="a bench log: print its read, run nothing")
    ap.add_argument("--gen3", default=None)
    ap.add_argument("--encyclopedia", default=str(LOGS / "exp_r16_encyclopedia_all.json"))
    ap.add_argument("--cubby450m", default=None)
    ap.add_argument("--emitter-adapter", default=None)
    ap.add_argument("--tokenizer", default=None)
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--max-new", type=int, default=300)
    ap.add_argument("--exe", default=None)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--tag", default="", help="a name apart (a smoke run: _smoke)")
    a = ap.parse_args()
    if a.read:
        d = json.loads(pathlib.Path(a.read).read_text(encoding="utf-8"))
        r = read(d["rows"])
        print(json.dumps({k: ({kk: vv for kk, vv in v.items() if kk != "changed"} if isinstance(v, dict) else v)
                          for k, v in r.items()}, indent=1))
        return
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning import seat_retry as SR
    from cubbyllm.reasoning.learn import learn_and_answer
    from cubbyllm.reasoning.planner import QuestionPlan, normalize
    from exp_r11_search_learn import match
    import exp_0081_seat as seat81
    t0 = time.perf_counter()
    rows, world, known, src, seat = setup(a)
    session = cc.CubelangSession(exe=a.exe); calls = collections.Counter()

    def run_fn(source, fn):
        calls["vm"] += 1; return session.run(source, fn=fn)

    def dispose(rels, seed):
        plan = QuestionPlan(relations=[None] + list(rels[1:]), tail=f"{rels[0]} of {seed}", n_hop=len(rels))
        lr = learn_and_answer(q_now[0], lambda q, k: [], run_fn, store=world, known=known, source=src,
                              tau_vm=TAU_VM.get(plan.n_hop, 0.2202), top_k=3, max_repairs=1, plan=plan)
        return bool(lr.result.verified), lr.result.reason, lr

    q_now = [""]
    first = lambda q: seat81.emit(seat, q, "off", a.max_new, known)                     # noqa: E731
    propose = lambda arm, rels, why: SR.proposals(seat, q_now[0], q_now[0], rels, why, arm, a.max_new)  # noqa: E731
    stem = f"exp_0084_r17_s{a.seed}{a.tag}_{datetime.date.today().isoformat()}"
    progress = LOGS / f"_exp_0084_r17_s{a.seed}{a.tag}.rows.jsonl"           # scratch: a crash resumes here (--resume)
    out_rows = [json.loads(l) for l in open(progress, encoding="utf-8")] if a.resume and progress.exists() else []
    if not a.resume:
        progress.write_text("", encoding="utf-8")
    done = {r["i"] for r in out_rows}
    print(f"gen-3 held split, {len(rows)} rows (seed {a.seed}) | {seat.described} | arms {ARMS}", flush=True)
    for i, r in enumerate(rows):
        if i in done:
            continue
        q_now[0] = r["prompt"]
        row = {"i": i, "wording": r.get("wording"), "n_hop": r.get("n_hop"),
               **one(r["prompt"], r["gold"], first, propose, dispose, lambda x, g: match(x, g, normalize))}
        out_rows.append(row)
        with open(progress, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        if len(out_rows) % 50 == 0:
            print(f"  {len(out_rows)}/{len(rows)} ({time.perf_counter() - t0:.0f}s) " + " | ".join(
                f"{arm}: right {sum(x['arms'][arm]['final'] == 'correct' for x in out_rows)} "
                f"WRONG {sum(x['arms'][arm]['final'] == 'WRONG' for x in out_rows)}" for arm in ARMS), flush=True)
    session.close()
    out_rows.sort(key=lambda x: x["i"])
    res = read(out_rows)
    out = {"order": "0084", "n": len(rows), "seed": a.seed, "arms": list(ARMS), "card": seat.described["card"],
           "seat": seat.described, "retry": {"K": SR.K, "temperature": SR.TEMPERATURE, "top_k": SR.TOP_K,
                                             "feedback": SR.FEEDBACK, "other": SR.OTHER},
           "read": res, "rows": out_rows, "vm_calls": calls["vm"], "wall_s": round(time.perf_counter() - t0, 1)}
    (LOGS / f"{stem}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("kill", "met")}), f"| wrote {stem}.json", flush=True)


if __name__ == "__main__":
    main()
