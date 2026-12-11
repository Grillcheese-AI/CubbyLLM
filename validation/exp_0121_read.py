"""exp_0121_read - order 0121's read: arm C (the emitter states the problem as constraints) on GSM8K dev, the real VM.

Per question, the slot table is the rows' and 0078's read's (digits, number words, the arithmetic world's unit facts
as ``$K`` slots)
and the prompt is ``Question:`` with its slots, then ``Constraints:``. One greedy set (reported) and k sampled sets
(temperature 0.7, top-k 40, one batched decode seeded by the question's place, as 0078's first step). Each set is
judged alone (`judge`): read by the grammar, filled by the host, solved by 0119's Z3 helper, certified by the VM
(every equation holds, the set shown unique); its answer is the certified value, else None with the cause. The rows
have 0078's shape, so 0078's speak rule reads them unchanged: the answer is spoken at m of k (`speak_vote`), else
refused.

    python validation/exp_0121_read.py --arm c --export <base450m_cont/grilly> --adapter <arm C> \\
        --tokenizer <tokenizer.json> --data <emitter_sft_v12e_w_slots.jsonl> --out validation/logs/gsm8k_dev_read_c_<date>.jsonl
    python validation/exp_0121_read.py --score <rows> [--pf <rows on the program-first 236>] --log <summary.json>

`--score` (pre-registered, the order's acceptance): dev 80:200 at the frozen k 8 and m 7, right / wrong / refused, and
the gate (37 right, 0 wrong) and the kill (fewer than 32 right, or any wrong); reported beside it: the 209 split at the
same k and m and its own chosen m, the program-first 236 when given, and the refusals by cause.

Wiring: STANDALONE (an experiment; order 0121).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE, os.path.join(ROOT, "validation", "sft")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cubbyllm.reasoning import constraints as K  # noqa: E402
from cubbyllm.reasoning.slots import extract, num_value  # noqa: E402

__wiring__ = "STANDALONE"

TEMPERATURE, TOP_K, KTRIES, M, MAX_NEW = 0.7, 40, 8, 7, 256
GATE, KILL = 37, 32


def table_of(question: str):
    """The question's slots as the rows had them (`slot_record` with the world) and 0078's `Chain` makes them."""
    from cubbyllm.reasoning.arith_world import ArithmeticWorld
    return extract(question, None, numbers=True, words=True, constants=ArithmeticWorld().constants(question))


def prompt_of(table) -> str:
    return K.HEAD + table.annotate().strip() + K.TAIL


def judge(raw: str, table, helper, vm) -> tuple[str | None, str | None]:
    """One emitted set -> (its certified answer, None) or (None, the cause it is refused)."""
    form = K.read(raw)
    if form is None:
        return None, "not a constraint set"
    filled = K.fill(form, {s.id[1:]: num_value(s.filled) for s in table.spans})
    if filled is None:
        return None, "a slot the host does not have"
    got = helper.propose(K.ROUTE + filled)
    if not got.get("ok"):
        why = str(got.get("why"))
        return None, "Z3's limit" if why.startswith(("cap", "Z3: unknown")) else f"Z3: {why[:40]}"
    if not got.get("sat"):
        return None, "no solution"
    sys_, asked = K.system(filled)
    v, how = K.certify(vm, sys_, got["model"], asked)
    return (v, None) if v is not None else (None, how.split(":")[0])


def run(a) -> None:
    from exp_0078_dev_read import _ids, load
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning.math_helper import MathHelper
    from cubbyllm.reasoning.math_turn import session_vm
    recs = list(enumerate(load(a.data)))
    if a.limit:
        recs = recs[:a.limit]
    if a.ids:
        ids = set(_ids(a.ids))
        recs = [(i, r) for i, r in recs if r["id"] in ids]
    done = {json.loads(ln)["id"] for ln in open(a.out, encoding="utf-8")} if os.path.exists(a.out) else set()
    if a.ckpt:
        from dev_read_torch import TorchStepEmitter
        emitter = TorchStepEmitter(a.ckpt, a.adapter, a.tokenizer)
    else:
        from cubbyllm.emit.seats_450m import Cubby450mEmitter
        emitter = Cubby450mEmitter(a.export, a.adapter, a.tokenizer)
    session = cc.CubelangSession()
    vm, t0, n = session_vm(session), time.perf_counter(), 0
    try:
        with MathHelper() as helper, open(a.out, "a", encoding="utf-8") as f:
            for i, r in recs:
                if r["id"] in done:
                    continue
                table = table_of(r["question"])
                p = prompt_of(table)
                q0 = time.perf_counter()
                g, gwhy = judge(emitter.emit(p, max_new_tokens=a.max_new), table, helper, vm)
                q1 = time.perf_counter()
                if hasattr(emitter, "emit_rows"):
                    raws = emitter.emit_rows([p] * a.k, max_new_tokens=a.max_new, temperature=TEMPERATURE,
                                             top_k=TOP_K, seed=i * 100)
                else:
                    raws = emitter.emit_samples(p, a.k, max_new_tokens=a.max_new, temperature=TEMPERATURE,
                                                top_k=TOP_K, seed=i * 100 * 100)
                ts = [dict(zip(("answer", "refused"), judge(raw, table, helper, vm))) for raw in raws]
                q2 = time.perf_counter()
                f.write(json.dumps({"id": r["id"], "i": i, "gold": r["gold"], "arm": a.arm, "adapter": emitter.name,
                                    "greedy": {"answer": g, "refused": gwhy, "steps": []}, "tries": ts,
                                    "seconds": {"greedy": round(q1 - q0, 2), "tries": round(q2 - q1, 2)}}) + "\n")
                f.flush()
                n += 1
                print(f"  {n}/{len(recs)} {r['id']} greedy {q1 - q0:.1f}s tries {q2 - q1:.1f}s | "
                      f"mean {(time.perf_counter() - t0) / n:.1f}s a question", flush=True)
    finally:
        session.close()


def causes(rows: list[dict], k: int = KTRIES, m: int = M) -> dict:
    """Why each refused question was refused, at k and m: the votes split, or every try refused (by its most common
    cause)."""
    from exp_0078_dev_score import num
    from cubbyllm.reasoning.speak_vote import vote
    out = Counter()
    for r in rows:
        ts = r["tries"][:k]
        v = vote([num(t["answer"]) for t in ts], m)
        if v["answer"] is not None:
            continue
        said = [t for t in ts if t["answer"] is not None]
        if said:
            out["the votes split (or too few certified)"] += 1
        else:
            out[f"every try refused: {Counter(t['refused'] for t in ts).most_common(1)[0][0]}"] += 1
    return dict(out.most_common())


def score(a) -> dict:
    from exp_0078_dev_score import HELD, greedy, held_read, load_rows, num
    from cubbyllm.reasoning.speak_vote import choose_m
    rows = load_rows(a.score)
    held = [r for r in rows if HELD[0] <= r["i"] < HELD[1]]
    rest = [r for r in rows if not HELD[0] <= r["i"] < HELD[1]]
    h = held_read(held, KTRIES, M)
    at = h["at m"] or {"right": 0, "wrong": 0, "refused": len(held)}
    out = {"order": "0121", "rows": os.path.basename(a.score), "k": KTRIES, "m": M,
           "held 80:200": {**h, "greedy": greedy(held), "refusals": causes(held)},
           "gate": {"line": f">= {GATE} right and 0 wrong", "met": at["right"] >= GATE and at["wrong"] == 0},
           "kill": {"line": f"< {KILL} right or any wrong", "hit": at["right"] < KILL or at["wrong"] > 0},
           "split 209": {"questions": len(rest), "at k 8 m 7": choose_m(
               [([num(t["answer"]) for t in r["tries"][:KTRIES]], float(r["gold"])) for r in rest], KTRIES)
               ["by m"].get(M), "greedy": greedy(rest), "refusals": causes(rest)}}
    if a.pf:
        pf = load_rows(a.pf)
        out["program-first 236"] = {**held_read(pf, KTRIES, M), "greedy": greedy(pf), "refusals": causes(pf)}
    return out


def statable(a) -> dict:
    """How many problems the rule-converted form states (their gold programs through `from_program`, filled, solved,
    certified, equal to the gold), how many of those need a constant the question does not hold (the emitter must
    write it: the bat and the ball's 2), and why the rest are not stated; dev by part (80:200, the 209), or a file."""
    from exp_0078_dev_read import load
    from exp_0078_dev_score import HELD
    from validation.builders.constraints_0121 import values
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning.math_helper import MathHelper
    from cubbyllm.reasoning.math_turn import session_vm
    out: dict = {}
    session = cc.CubelangSession()
    try:
        with MathHelper() as helper:
            vm = session_vm(session)
            for path in [p for p in (a.data, a.pf) if p]:
                for i, r in enumerate(load(path)):
                    part = "236" if path == a.pf else ("80:200" if HELD[0] <= i < HELD[1] else "209")
                    c = out.setdefault(part, Counter())
                    c["problems"] += 1
                    form = K.from_program(r["program"])
                    filled = K.fill(form, values(r["spans"])) if form else None
                    if filled is None:
                        c["not stated: the program does not convert"] += 1
                        continue
                    got = helper.propose(K.ROUTE + filled)
                    sys_, asked = K.system(filled)
                    v, how = K.certify(vm, sys_, got["model"], asked) if got.get("sat") else (None, "no solution")
                    if v is None or abs(float(v) - float(r["gold"])) > 1e-6 * max(1.0, abs(float(r["gold"]))):
                        c[f"not stated: {'differs from the gold' if v is not None else how.split(':')[0]}"] += 1
                        continue
                    c["stated"] += 1
                    if any(re.search(r"(?<![\w$.])\d+(?:\.\d+)?", ln.split("=", 1)[1]) for ln in form.lines):
                        c["stated, with a constant the question does not hold"] += 1
    finally:
        session.close()
    return {k: dict(sorted(v.items())) for k, v in out.items()}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="c")
    ap.add_argument("--export", default="", help="the grilly2 export (home card)")
    ap.add_argument("--ckpt", default="", help="the torch base checkpoint instead (Colab): TorchStepEmitter")
    ap.add_argument("--adapter", default="")
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--data", default="", help="emitter_sft_v12e_w_slots.jsonl (dev), or pf_heldout_eval_w_slots.jsonl")
    ap.add_argument("--out", default="")
    ap.add_argument("--k", type=int, default=KTRIES)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--max-new", type=int, default=MAX_NEW)
    ap.add_argument("--score", default="", help="a rows file: the acceptance read")
    ap.add_argument("--pf", default="", help="with --score: the rows on the program-first 236")
    ap.add_argument("--statable", action="store_true", help="the gold programs through the rule (--data, --pf)")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    if a.statable:
        out = {"order": "0121", "statable": statable(a)}
        if a.log:
            open(a.log, "w", encoding="utf-8").write(json.dumps(out, indent=1) + "\n")
        print(json.dumps(out, indent=1))
        return
    if a.score:
        out = score(a)
        text = json.dumps(out, indent=1)
        if a.log:
            open(a.log, "w", encoding="utf-8").write(text + "\n")
        print(text)
        return
    run(a)


if __name__ == "__main__":
    main()
