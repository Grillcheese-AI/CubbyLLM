"""validation/system_eval/read_0101.py -- order 0101's read of its arms: the regression check, then against now, the
funnel, wrong among spoken, French beside English.

  the regression   the arm with the flags of 2026-11-10 (``then``) against that day's records on the same ids: every
                   question whose spoken flag, verdict, answer or refusal differs, with what differs upstream of it
                   (the seat's prompt, the plan, a live fact) as a lead for the cause; the cause itself is read by
                   hand and written in the order's Report
  then -> now      every verdict that changed between the two arms of today, with the reason and the checks the
                   record names (the flag behind it is read from those)
  the funnel       each question's last step: no plan; a plan the host refused; a walk that failed; the fact missing;
                   a namesake asked back; spoken (``other``: a profile of an item or a question about Cubby, which are
                   not fact answers), with the proposer and the time
  wrong of spoken  matched answers are right; an unmatched one takes its read (2026-11-10's reads with Cowork's two
                   changes, then 0101's ``reads``: {set, question, said, read: right | wrong | debatable | asked_back
                   | asked_back_likely_missing, why}; a later line wins); a debatable answer is counted wrong and said
                   apart; a namesake list read ``asked_back*`` is step 4's "a namesake asked back", not spoken (Cowork,
                   2026-12-12, on webq:1529), and the likely item missing from it is counted apart; the Wilson 95%
                   interval, set by set
  Mintaka          English and French on the same ids: spoken in both, in one, in none; the same answer or not

    python validation/system_eval/read_0101.py --run <run_0101 dir> [--reads <jsonl>] [--out <json>]

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"

SETS = ("simpleqa", "nq", "webq")
OLD = {"simpleqa": "run_0055_after/c_simpleqa.jsonl", "nq": "run_0055_after/nq_final2/c_gather_nq.jsonl",
       "webq": "run_0055_after/c_webq.jsonl"}
STEPS = ("no_plan", "host_refused", "walk_failed", "fact_missing", "namesake_asked", "other", "spoken")
FUNNEL = {"no_plan": "no_plan", "plan_does_not_cover_question": "no_plan", "emit_error": "no_plan",
          "unparseable": "no_plan",
          "unknown_relation": "host_refused", "ambiguous_relation": "host_refused", "class_mismatch": "host_refused",
          "answer_type_mismatch": "host_refused", "time_mismatch": "host_refused", "time_undated": "host_refused",
          "vm_verify_failed": "host_refused", "contested": "host_refused", "latent_only": "host_refused",
          "attributed_only": "host_refused",
          "entity_unresolved": "walk_failed", "ambiguous_hop": "walk_failed", "relation_paths_overflow": "walk_failed",
          "no_rule": "walk_failed", "rule_split": "walk_failed",
          "retrieval_exhausted": "fact_missing", "no_path": "fact_missing", "no_events_for_date": "fact_missing",
          "ambiguous_entity": "namesake_asked",
          "profile": "other", "self": "other"}
COWORK_2026_11_11 = {"where was barack hussein obama sr born": "debatable"}   # Cowork's read of the "after"
FIELDS = ("spoken", "verdict", "answer", "refusal")


def head(reason) -> str:
    return str(reason or "no_plan").split(":")[0].strip()


ASKED_BACK = ("asked_back", "asked_back_likely_missing")


def step(rec: dict) -> str:
    """The question's last step (module doc); a reason no step names is ``host_refused`` when its kind is a check's,
    else ``other:<reason>`` (listed, so a new reason is seen)."""
    if rec.get("asked_back"):
        return "namesake_asked"
    if rec.get("spoken"):
        return "spoken"
    h = head(rec.get("reason"))
    return FUNNEL.get(h) or f"other:{h}"


def load(path: str) -> dict:
    return {r["id"]: r for r in map(json.loads, open(path, encoding="utf-8")) if r}


def arm(run: str, name: str, bench: str) -> dict:
    for f in (f"c_gather_{bench}.jsonl", f"c_{bench}.jsonl"):
        p = os.path.join(run, name, f)
        if os.path.exists(p):
            return load(p)
    return {}


def regression(old: dict, then: dict) -> dict:
    diffs = []
    for i, r in then.items():
        o = old.get(i)
        if o is None:
            diffs.append({"id": i, "missing_then": True})
            continue
        d = {k: [o.get(k), r.get(k)] for k in FIELDS if o.get(k) != r.get(k)}
        if not d:
            continue
        lead = ("prompt" if o.get("prompt") != r.get("prompt") else "plan" if o.get("plan") != r.get("plan")
                else "live fact" if "wikidata" in (o.get("facts_from"), r.get("facts_from")) else "same prompt and plan")
        diffs.append({"id": i, "question": r["question"], "diff": d, "reason": [o.get("reason"), r.get("reason")],
                      "lead": lead})
    return {"n": len(then), "same": len(then) - len(diffs), "differ": len(diffs), "rows": diffs}


def changed(then: dict, now: dict) -> list:
    out = []
    for i, r in now.items():
        t = then.get(i) or {}
        if (t.get("verdict"), t.get("answer")) != (r.get("verdict"), r.get("answer")):
            out.append({"id": i, "question": r["question"], "then": [t.get("verdict"), t.get("answer"), t.get("reason")],
                        "now": [r.get("verdict"), r.get("answer"), r.get("reason")], "checks": r.get("checks")})
    return out


def funnel(recs: dict) -> dict:
    steps = collections.Counter(step(r) for r in recs.values())
    by = collections.Counter(f"{step(r)}|{r.get('proposer')}" for r in recs.values())
    walls = sorted(r.get("wall_s") or 0.0 for r in recs.values())
    return {"steps": {s: steps.get(s, 0) for s in STEPS} | {k: v for k, v in steps.items() if k not in STEPS},
            "by_proposer": dict(sorted(by.items())), "wall_s": {"sum": round(sum(walls), 1),
            "mean": round(sum(walls) / max(1, len(walls)), 3), "p50": walls[len(walls) // 2] if walls else None,
            "max": walls[-1] if walls else None}}


def reads_from(paths: list[str]) -> dict:
    """{(set, question key, said): read}: 2026-11-10's reads of C's answers, Cowork's changes, then 0101's."""
    from system_eval.bench import qkey
    out = {}
    d = json.load(open(os.path.join(os.path.dirname(VAL), "validation", "logs", "system_eval_after_2026-11-10.json"),
                       encoding="utf-8"))
    for r in d["unmatched_read"]:
        if r.get("arm") == "c":
            q = qkey(r["question"])
            out[(r["bench"], q, str(r["said"]))] = COWORK_2026_11_11.get(q, r["read"])
    for p in paths:
        for r in map(json.loads, open(p, encoding="utf-8")):
            out[(r["set"], qkey(r["question"]), str(r["said"]))] = r["read"]
    return out


def read_of(r: dict, bench: str, reads: dict):
    from system_eval.bench import qkey
    return reads.get((bench, qkey(r["question"]), str(r.get("answer")))) or \
        reads.get((bench, qkey(r["question"]), str(r.get("said"))))


def mark_asked_back(recs: dict, bench: str, reads: dict) -> dict:
    """A spoken namesake list read ``asked_back*`` takes step 4's "a namesake asked back" (``asked_back`` = its read)."""
    for r in recs.values():
        if r.get("spoken") and r.get("verdict") != "right" and read_of(r, bench, reads) in ASKED_BACK:
            r["asked_back"] = read_of(r, bench, reads)
    return recs


def wrong_of_spoken(recs: dict, bench: str, reads: dict) -> dict:
    from system_eval.grade import wilson
    spoken = [r for r in recs.values() if r.get("spoken") and not r.get("asked_back")]
    c, unread, wrong_ids = collections.Counter(r["asked_back"] for r in recs.values() if r.get("asked_back")), [], []
    for r in spoken:
        if r["verdict"] == "right":
            c["matched"] += 1
            continue
        got = read_of(r, bench, reads)
        if got is None:
            unread.append({"id": r["id"], "question": r["question"], "said": r.get("said"), "answer": r.get("answer"),
                           "golds": r.get("golds")})
        c[f"read_{got}" if got else "unread"] += 1
        if got in ("wrong", "debatable"):
            wrong_ids.append(r["id"])
    wrong = c["read_wrong"] + c["read_debatable"]
    lo, hi = wilson(wrong, len(spoken))
    return {"spoken": len(spoken), **dict(c), "wrong": wrong, "rate": round(wrong / max(1, len(spoken)), 4),
            "ci95": [round(lo, 4), round(hi, 4)], "line_1pct": "nothing spoken" if not spoken else "met" if hi <= 0.01 else ("not met" if wrong / max(1, len(spoken)) > 0.01 else "open: the interval passes 1%"),
            "to_read": unread, "wrong_ids": wrong_ids,
            "asked_back_ids": [r["id"] for r in recs.values() if r.get("asked_back")]}


def languages(en: dict, fr: dict) -> dict:
    c = collections.Counter()
    for i, e in en.items():
        f = fr.get(i) or {}
        se, sf = bool(e.get("spoken")), bool(f.get("spoken"))
        c["both" if se and sf else "en_only" if se else "fr_only" if sf else "neither"] += 1
        if se and sf:
            c["same_answer" if e.get("answer") == f.get("answer") else "different_answer"] += 1
        c[f"steps|{step(e)}|{step(f)}"] += 1
    return dict(sorted(c.items()))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--reads", action="append", default=[])
    ap.add_argument("--then", default="then", help="the folder of the arm with 2026-11-10's flags, under --run")
    ap.add_argument("--now", default="now", help="the folder of the arm as served today, under --run")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    se = os.path.dirname(os.path.normpath(a.run))
    reads = reads_from(a.reads)
    out = {"regression": {}, "changed": {}, "funnel": {}, "wrong_of_spoken": {}}
    for b in SETS:
        then, now = mark_asked_back(arm(a.run, a.then, b), b, reads), mark_asked_back(arm(a.run, a.now, b), b, reads)
        if then:
            out["regression"][b] = regression(load(os.path.join(se, OLD[b])), then)
            out["wrong_of_spoken"][f"then_{b}"] = wrong_of_spoken(then, b, reads)
        if then and now:
            out["changed"][b] = changed(then, now)
        if now:
            out["funnel"][b] = funnel(now)
            out["wrong_of_spoken"][b] = wrong_of_spoken(now, b, reads)
    en = mark_asked_back(arm(a.run, a.now, "mintaka_en"), "mintaka_en", reads)
    fr = mark_asked_back(arm(a.run, a.now, "mintaka_fr"), "mintaka_fr", reads)
    for name, recs in (("mintaka_en", en), ("mintaka_fr", fr)):
        if recs:
            out["funnel"][name] = funnel(recs)
            out["wrong_of_spoken"][name] = wrong_of_spoken(recs, name, reads)
    if en and fr:
        out["languages"] = languages(en, fr)
    out["wrong_ids"] = {k: v.pop("wrong_ids") for k, v in out["wrong_of_spoken"].items()}
    out["asked_back_ids"] = {k: v.pop("asked_back_ids") for k, v in out["wrong_of_spoken"].items()}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
