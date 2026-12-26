"""validation/regression_0155.py -- order 0155's regression at the freeze (Cowork's ruling 8), on the six reads
`reg0155_*` made from a clean worktree at the frozen commit:
- **a. 0150's A classes:** the stage against the bench's `place` arm (both placement flags, the tier's off): the
  same counts by class (0150's scorer: the answer's outcome, the item, a wrong certified).
- **b. 0157's 360 and 0158's 430 with both placement flags** (their benches' `new` arm) against 0158's stage on each
  set, `reg0158_r0157_new` and `acc0158_new` (both at `71ba3358`; Cowork 07:24: `acc0157_new` predates 0158, whose
  Verdict lists the three rows that moved since): no row changes (its answer, or answered against refused). A
  refusal whose reason alone changed is listed apart.
- **c. the same two sets with the stage** against b's reads: no new wrong answer and no question answered right
  that is refused now (`relation_0156_score.versus`, the sets' own verdicts); every row that changes, with its cause
  (`moves_0155.cause`).

    python validation/regression_0155.py --dir <the frozen worktree's validation/logs> --out <json> [--part a|b|c]

A part whose reads aren't all there yet is skipped (so it can be run as each read ends).

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))

__wiring__ = "STANDALONE"

LOGS = pathlib.Path(__file__).resolve().parent / "logs"
BENCHES = "$CUBBY_DATASETS/benches"
T = "2026-12-25"
SETS = {"0150": f"{BENCHES}/loop_wrongs_0150/set.jsonl", "0157": f"{BENCHES}/relation_0157/acceptance/set.jsonl",
        "0158": f"{BENCHES}/relation_0158/acceptance/set.jsonl"}


def rows(path: pathlib.Path) -> dict:
    hist = path.with_name(path.name.replace(".jsonl", ".history.jsonl"))
    restated = {h["question"]: h.get("restated") for h in map(json.loads, hist.open(encoding="utf-8"))} \
        if hist.exists() else {}
    out = {}
    for d in map(json.loads, path.open(encoding="utf-8")):
        rec = dict(d["rec"])
        rec.setdefault("restated", restated.get(d["text"]))
        out[d["id"]] = (d["text"], rec)
    return out


def qset(set_id: str) -> dict:
    from cubbyllm.local_paths import expand
    return {q["id"]: q for q in map(json.loads, open(expand(SETS[set_id]), encoding="utf-8"))}


def part_a(d: pathlib.Path, names) -> dict | None:
    from loop_wrongs_0150_score import score_one
    off, on = d / f"reg0155_l0150_place_{T}.jsonl", d / f"reg0155_l0150_stage_{T}.jsonl"
    if not (off.exists() and on.exists()):
        return None
    qs, ro, rn = qset("0150"), rows(off), rows(on)
    if len(ro) < len(qs) or len(rn) < len(qs):
        return None
    counts, moved = {"place": collections.defaultdict(collections.Counter), "stage": collections.defaultdict(collections.Counter)}, []
    for i, q in qs.items():
        if q["part"] != "A":
            continue
        s = {}
        for arm, rr in (("place", ro), ("stage", rn)):
            v = score_one(q, rr[i][1], names)
            s[arm] = v
            c = counts[arm][q["cls"]]
            c["n"] += 1
            c[f"answer:{v['answer']}"] += 1
            c[f"item:{v['item']}"] += 1
            c["certified_wrong"] += v["certified_wrong"]
        b, r = ro[i][1], rn[i][1]
        if (b.get("answer"), b.get("reason")) != (r.get("answer"), r.get("reason")):
            moved.append({"id": i, "text": rn[i][0], "place": [b.get("answer"), b.get("reason"), s["place"]["answer"]],
                          "stage": [r.get("answer"), r.get("reason"), s["stage"]["answer"]]})
    c = {arm: {k: dict(sorted(v.items())) for k, v in sorted(x.items())} for arm, x in counts.items()}
    return {"same_counts": c["place"] == c["stage"], "counts": c, "moved": moved}


def part_b(d: pathlib.Path, set_id: str) -> dict | None:
    old = LOGS / {"0157": "reg0158_r0157_new_2026-12-25.jsonl", "0158": "acc0158_new_2026-12-25.jsonl"}[set_id]
    new = d / f"reg0155_r{set_id}_new_{T}.jsonl"
    if not new.exists() or len(rows(new)) < len(qset(set_id)):
        return None
    ro, rn = rows(old), rows(new)
    changed, reason_only = [], []
    for i, (text, r) in rn.items():
        b = ro[i][1]
        if b.get("answer") != r.get("answer"):
            changed.append({"id": i, "text": text, "was": [b.get("answer"), b.get("reason")], "now": [r.get("answer"), r.get("reason")],
                            "fetched": [len(b.get("fetched") or []), len(r.get("fetched") or [])]})
        elif b.get("reason") != r.get("reason"):
            reason_only.append({"id": i, "was": b.get("reason"), "now": r.get("reason")})
    return {"against": old.name, "rows": len(rn), "changed": changed, "reason_only": reason_only, "holds": not changed}


def part_c(d: pathlib.Path, set_id: str, names) -> dict | None:
    from moves_0155 import cause
    from relation_0156_score import versus, outcome
    base, stage = d / f"reg0155_r{set_id}_new_{T}.jsonl", d / f"reg0155_r{set_id}_stage_{T}.jsonl"
    qs = qset(set_id)
    if not (base.exists() and stage.exists()) or len(rows(stage)) < len(qs) or len(rows(base)) < len(qs):
        return None
    v = versus(qs, str(stage), str(base), names)
    ro, rn = rows(base), rows(stage)
    changes = collections.Counter()
    listed = []
    for i, (text, r) in rn.items():
        b = ro[i][1]
        if (b.get("answer"), b.get("reason"), b.get("tier")) == (r.get("answer"), r.get("reason"), r.get("tier")):
            continue
        why = cause(b, r, False)
        ob, orr = outcome(qs[i], b, names), outcome(qs[i], r, names)
        changes[why] += 1
        listed.append({"id": i, "text": text, "cause": why, "was": [b.get("answer"), b.get("reason"), b.get("tier")],
                       "now": [r.get("answer"), r.get("reason"), r.get("tier")],
                       "verdict": [ob.get("answer", ob.get("made")), orr.get("answer", orr.get("made"))]})
    holds = not v["right_there_not_here"] and not v["wrong_here_not_there"]
    return {"versus": v, "holds": holds, "changes_by_cause": dict(changes), "changes": listed}


def main(argv=None) -> int:
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="the frozen worktree's validation/logs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--part", choices=("a", "b", "c"))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    d, names = pathlib.Path(a.dir), Store().names
    out = {}
    if a.part in (None, "a"):
        out["a: 0150's A, stage against place"] = part_a(d, names)
    for s in ("0157", "0158"):
        if a.part in (None, "b"):
            out[f"b: {s}, both placement flags, against 0158's stage read"] = part_b(d, s)
        if a.part in (None, "c"):
            out[f"c: {s}, the stage against both placement flags"] = part_c(d, s, names)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        if v is None:
            print(f"{k}: not read yet")
            continue
        brief = {x: (len(y) if isinstance(y, list) else y) for x, y in v.items() if x not in ("counts", "versus")}
        if "versus" in v:
            brief.update({x: f"{len(y)}: {y[:8]}" for x, y in v["versus"].items() if x != "read"})
        print(f"{k}: {brief}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
