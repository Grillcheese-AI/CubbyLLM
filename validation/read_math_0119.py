"""Order 0119's read: every held question (`builders/math_set_0119.py`) through MathTurn (the grammar, the sandboxed
helper, the VM's checks), graded against the set's own exact gold.

    python validation/read_math_0119.py --set validation/logs/math_set_0119.jsonl --out validation/logs/math_read_0119_<date>.json

Outcomes: right; wrong (an answer spoken that is not the gold: the kill line); refused (with its reason); partial
(roots spoken, each right, but not said to be all of them). For system_none, a refusal naming a conflict is right.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
import time
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def grade(row: dict, rec: dict | None) -> tuple[str, str]:
    kind, gold = row["kind"], row["gold"]
    if rec is None:
        return "refused", "not read as mathematics"
    if kind == "system_none":
        if rec.get("ok"):
            return "wrong", f"said {rec.get('answer')} for a system with no solution"
        return ("right", "conflict named") if rec.get("conflict") else ("refused", rec.get("refused", ""))
    if not rec.get("ok"):
        return "refused", rec.get("refused", "")
    ans = rec.get("answer", "")
    if kind in ("arith_int", "arith_dec", "fraction", "percent"):
        try:
            return ("right", "") if F(ans) == F(gold) else ("wrong", f"{ans} != {gold}")
        except (ValueError, ZeroDivisionError):
            return "wrong", f"unreadable {ans!r}"
    if kind in ("linear", "quadratic"):
        got = sorted(F(r) for r in rec.get("roots", []))
        want = sorted(F(g) for g in gold)
        if got == want and rec.get("all"):
            return "right", ""
        if set(got) <= set(want) and not rec.get("all"):
            return "partial", "roots right, not said to be all"
        return "wrong", f"{got} != {want}"
    if kind == "expand":
        import sympy as S
        from cubbyllm.reasoning.math_parse import expression
        e = expression(ans)
        if e is None:
            return "wrong", f"unreadable {ans!r}"
        x = S.Symbol("x")
        p = S.Poly(S.expand(e.doit()), x)
        got = [int(p.coeff_monomial(x ** k)) for k in (2, 1, 0)]
        return ("right", "") if got == gold else ("wrong", f"{got} != {gold}")
    if kind == "system":
        model = {k: v.strip() for k, v in (kv.split("=") for kv in ans.split(", "))}
        model = {k.strip(): v for k, v in model.items()}
        if model != gold:
            return "wrong", f"{model} != {gold}"
        return ("right", "") if rec.get("unique") else ("partial", "a solution, not shown unique")
    return "wrong", f"no grader for {kind}"


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning.math_turn import MathTurn, session_vm
    rows = [json.loads(l) for l in open(a.set, encoding="utf-8")]
    if a.limit:
        by = collections.defaultdict(list)
        for r in rows:
            by[r["kind"]].append(r)
        rows = [r for v in by.values() for r in v[:a.limit]]
    out, t0 = [], time.time()
    with cc.CubelangSession() as s:
        turn = MathTurn(session_vm(s))
        try:
            for i, row in enumerate(rows):
                rec = turn.answer(row["q"])
                verdict, why = grade(row, rec)
                out.append({"id": row["id"], "kind": row["kind"], "lang": row["lang"], "verdict": verdict, "why": why,
                            "answer": (rec or {}).get("answer"), "helper_ms": (rec or {}).get("helper_ms"),
                            "check_ms": (rec or {}).get("check_ms")})
                if (i + 1) % 500 == 0:
                    print(f"{i + 1}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
        finally:
            turn.helper.close()
    kinds = {}
    for k in dict.fromkeys(r["kind"] for r in out):
        rs = [r for r in out if r["kind"] == k]
        c = collections.Counter(r["verdict"] for r in rs)
        reasons = collections.Counter(r["why"].split(":")[0][:60] for r in rs if r["verdict"] == "refused")
        h = [r["helper_ms"] for r in rs if r["helper_ms"] is not None]
        v = [r["check_ms"] for r in rs if r["check_ms"] is not None]
        kinds[k] = {"n": len(rs), **{x: c.get(x, 0) for x in ("right", "wrong", "refused", "partial")},
                    "right_rate": round(c.get("right", 0) / len(rs), 4), "refusals": dict(reasons.most_common(5)),
                    "helper_ms_median": statistics.median(h) if h else None, "helper_ms_p95": pct(h, 0.95),
                    "check_ms_median": statistics.median(v) if v else None, "check_ms_p95": pct(v, 0.95),
                    "by_lang": {lg: sum(1 for r in rs if r["lang"] == lg and r["verdict"] == "right") for lg in ("en", "fr")}}
    summary = {"order": "0119", "set": a.set, "n": len(out), "wall_s": round(time.time() - t0, 1),
               "wrong_total": sum(1 for r in out if r["verdict"] == "wrong"), "kinds": kinds}
    Path(a.out).write_text(json.dumps({"summary": summary, "rows": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
