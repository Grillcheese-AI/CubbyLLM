"""validation/regression_0162.py -- order 0162's regression (its Acceptance), row by row on the answer and the reason,
on reads made from a clean worktree at the build to be frozen (the run script's jobs ``off_*`` and ``on_*``):

- **with ``CB_FIRST_ASK`` off: no row changes** (a refusal whose reason alone changed breaks it too):
  - 0160's 375 in each arm (`bench_0162 --flag-off`) against 0160's acceptance reads (`acc0160_<arm>`);
  - 0159's 320 with its stage (`bench_fr_0159`) against its read (`fr0159_stage`);
  - 0158's 430 with the two placement flags alone (`bench_relation_0158 --arm new`) against `acc0158_new`;
- **with it on: no right answer lost and no new wrong; the rows that change, each with its cause:**
  - 0160's 375 in each arm (`bench_0162`) against `acc0160_<arm>`, both scored by `score_0162`;
  - 0159's 320 and 0158's 430, as above with the flag set, against the same reads;
  - 0155's 206 with 0160's stage arm and the flag against 0160's read of it (`reg0160_on_t0155`): 0155's two kills
    hold (a wrong current value 0; an ended fact said in the present 0), and no current row is read as the past.

The cause of a change is read from the two turns' records (offline, no rule re-run): the seed changed (rules 2 and 3:
the possessive, the longer run); a translation into a name the property table gives the plan's relation (rule 4, the
replan); the plan's relations or translations changed otherwise (rule 1, the split); else the two reasons. A part
whose read is not all there yet is skipped.

    python validation/regression_0162.py --dir <the worktree's validation/logs> --out <json>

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
from regression_0155 import LOGS, qset, rows  # noqa: E402
from regression_0159 import _set  # noqa: E402
from regression_0160 import unchanged  # noqa: E402

__wiring__ = "STANDALONE"

T = "2026-12-25"
ARMS = ("served", "stage")


def cause(b: dict, r: dict, table=None) -> str:
    from cubbyllm.reasoning.place_relation import load, one
    t = table if table is not None else load()
    if (b.get("seed") or "") != (r.get("seed") or ""):
        return "the seed (rules 2 and 3)"
    new = [tuple(x) for x in r.get("aliased") or [] if list(x) not in (b.get("aliased") or [])]
    if any(len(x) == 2 and one(x[0], t) is not None and one(x[0], t) == one(x[1], t) for x in new):
        return "the replan (rule 4)"
    if (b.get("plan"), b.get("aliased")) != (r.get("plan"), r.get("aliased")):
        return "the split (rule 1)"
    return f"other: {b.get('reason')} -> {r.get('reason')}"


def changes(qs: dict, ro: dict, rn: dict, names, verdict, table=None) -> dict:
    by, listed, lost, wrong = collections.Counter(), [], [], []
    for i, (text, r) in rn.items():
        b = ro[i][1]
        if (b.get("answer"), b.get("reason")) == (r.get("answer"), r.get("reason")):
            continue
        was, now = verdict(qs[i], b, names), verdict(qs[i], r, names)
        why = cause(b, r, table)
        by[why] += 1
        listed.append({"id": i, "text": text, "cause": why, "was": [b.get("answer"), b.get("reason"), was],
                       "now": [r.get("answer"), r.get("reason"), now]})
        lost += [i] if was == "right" and now != "right" else []
        wrong += [i] if now == "wrong" and was != "wrong" else []
    return {"rows": len(rn), "right_lost": lost, "new_wrong": wrong, "by_cause": dict(by), "changes": listed,
            "holds": not lost and not wrong}


def _qs(path: str) -> dict:
    from cubbyllm.local_paths import expand
    return {q["id"]: q for q in map(json.loads, open(expand(path), encoding="utf-8"))}


def part_on(new: pathlib.Path, old: pathlib.Path, qs: dict, names, verdict) -> dict | None:
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    return {"against": old.name, **changes(qs, rows(old), rows(new), names, verdict)}


def part_on_375(d: pathlib.Path, arm: str, names) -> dict | None:
    import score_0162 as S
    qs = _qs("$CUBBY_DATASETS/benches/event_0160/acceptance/set.jsonl")
    return part_on(d / f"reg0162_on_a0160{arm}_{T}.jsonl", LOGS / f"acc0160_{arm}_{T}.jsonl", qs, names,
                   lambda q, rec, n: S.score_row(q, rec, n)["outcome"])


def part_on_206(d: pathlib.Path, names) -> dict | None:
    import fr_0159_score as F
    import tier_0155_score as K
    from relation_0156_score import outcome
    new, old = d / f"reg0162_on_t0155_{T}.jsonl", LOGS / f"reg0160_on_t0155_{T}.jsonl"
    qs, _path = _set("0155")
    out = part_on(new, old, qs, names, lambda q, rec, n: (lambda o: o.get("answer", o.get("made")))(outcome(q, rec, n)))
    if out is None:
        return None
    k = K.score(list(qs.values()), str(new))["classes"]
    kills = {"a wrong current value": sum(k.get(c, {}).get("kill", 0) for c in ("b_current", "h_current")),
             "an ended fact said in the present": sum(k.get(c, {}).get("outcome:present", 0) for c in
                                                      ("b_ended_statements", "b_ended_state", "h_ended_statements",
                                                       "h_ended_state"))}
    cur = F.current_line(list(qs.values()), {i: {"rec": r} for i, (_t, r) in rows(new).items()})
    return {**out, "kills_0155": kills, "current_rows": cur,
            "holds": out["holds"] and not any(kills.values()) and not cur["read_as_past"]}


def report(d: pathlib.Path, names) -> dict:
    import fr_0159_score as F
    from relation_0156_score import outcome
    out = {f"flag off: 0160's 375, {a}, against acc0160_{a}": unchanged(
        d / f"reg0162_off_a0160{a}_{T}.jsonl", LOGS / f"acc0160_{a}_{T}.jsonl", 375) for a in ARMS}
    out["flag off: 0159's 320, the stage, against its read"] = unchanged(
        d / f"reg0162_off_a0159_{T}.jsonl", LOGS / f"fr0159_stage_{T}.jsonl", 320)
    out["flag off: 0158's 430, the placement flags, against acc0158_new"] = unchanged(
        d / f"reg0162_off_r0158_{T}.jsonl", LOGS / f"acc0158_new_{T}.jsonl", 430)
    for a in ARMS:
        out[f"flag on: 0160's 375, {a}"] = part_on_375(d, a, names)
    out["flag on: 0159's 320, the stage"] = part_on(
        d / f"reg0162_on_a0159_{T}.jsonl", LOGS / f"fr0159_stage_{T}.jsonl",
        _qs("$CUBBY_DATASETS/benches/fr_0159/acceptance/set.jsonl"), names,
        lambda q, rec, n: F.score_row(q, rec, n)["outcome"])
    out["flag on: 0158's 430, the placement flags"] = part_on(
        d / f"reg0162_on_r0158_{T}.jsonl", LOGS / f"acc0158_new_{T}.jsonl", qset("0158"), names,
        lambda q, rec, n: (lambda o: o.get("answer", o.get("made")))(outcome(q, rec, n)))
    out["flag on: 0155's 206, 0160's stage arm"] = part_on_206(d, names)
    return out


def main(argv=None) -> int:
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="the worktree's validation/logs")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    out = report(pathlib.Path(a.dir), Store().names)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(f"{k}: " + ("not read yet" if v is None else json.dumps(
            {x: (len(y) if isinstance(y, list) else y) for x, y in v.items() if x not in ("current_rows",)},
            ensure_ascii=False)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
