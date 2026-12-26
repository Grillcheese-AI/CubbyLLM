"""validation/regression_0159.py -- order 0159's regression (its Acceptance), on the reads `reg0159_*` made from a
clean worktree with 0155's stage (`bench_fr_0159 --dev`), compared row by row on the answer and the reason:

- **0155's 206** against 0155's one read (`tier0155_stage_2026-12-25`): no row changes but the French birth rows
  (`r_birth`, French), and none of those turns wrong (0159's scorer). 0155's two kills hold on the new read (0155's
  scorer): a wrong current value 0; an ended fact said in the present 0. The current rows read as the past: 0.
- **0157's 360 and 0158's 430** against 0155's stage reads of them (`reg0155_r0157_stage`, `reg0155_r0158_stage`):
  no right answer lost, no new wrong (`relation_0156_score.versus`, the sets' own verdicts); every row that
  changes, with its cause (`moves_0155.cause`).
- **0158's 430 with the two placement flags alone** (ruling 7: rule c runs under `CB_PLACE_SUBJECT` with the tier
  off too, and 0158 was read before it existed), read with 0158's bench (`bench_relation_0158 --arm new`, the set's
  pinned hash) against `acc0158_new`: no row changes on the answer and the reason (a refusal whose reason alone
  changed is listed apart, and breaks the line too).

    python validation/regression_0159.py --dir <the worktree's validation/logs> --out <json>

A part whose read isn't all there yet is skipped (so it can be run as each read ends).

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

__wiring__ = "STANDALONE"

T = "2026-12-25"
CURRENT_CLS = ("b_current", "h_current")
ENDED_CLS = ("b_ended_statements", "b_ended_state", "h_ended_statements", "h_ended_state")


def _set(set_id: str) -> tuple:
    if set_id != "0155":
        return qset(set_id), None
    from cubbyllm.local_paths import expand
    path = expand("$CUBBY_DATASETS/benches/tier_0155/acceptance/set.jsonl")
    return {q["id"]: q for q in map(json.loads, open(path, encoding="utf-8"))}, path


def part_0155(d: pathlib.Path, names) -> dict | None:
    import fr_0159_score as F
    import tier_0155_score as K
    new, old = d / f"reg0159_t0155_{T}.jsonl", LOGS / f"tier0155_stage_{T}.jsonl"
    qs, _path = _set("0155")
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    ro, rn = rows(old), rows(new)
    moved, outside, wrong = [], [], []
    for i, (text, r) in rn.items():
        b, q = ro[i][1], qs[i]
        if (b.get("answer"), b.get("reason")) == (r.get("answer"), r.get("reason")):
            continue
        birth_fr = q["cls"] == "r_birth" and q["lang"] == "fr"
        now = F.score_row(q, r, names)["outcome"] if birth_fr else None
        moved.append({"id": i, "text": text, "was": [b.get("answer"), b.get("reason")],
                      "now": [r.get("answer"), r.get("reason")], "verdict": now})
        outside += [] if birth_fr else [i]
        wrong += [i] if now == "wrong" else []
    k = K.score(list(qs.values()), str(new))["classes"]
    kills = {"a wrong current value": sum(k.get(c, {}).get("kill", 0) for c in CURRENT_CLS),
             "an ended fact said in the present": sum(k.get(c, {}).get("outcome:present", 0) for c in ENDED_CLS)}
    cur = F.current_line(list(qs.values()), {i: {"rec": r} for i, (_t, r) in rn.items()})
    holds = not outside and not wrong and not any(kills.values()) and not cur["read_as_past"]
    return {"against": old.name, "rows": len(rn), "moved": moved, "moved_outside_french_births": outside,
            "turned_wrong": wrong, "kills_0155": kills, "current_rows": cur, "holds": holds}


def part_relation(d: pathlib.Path, set_id: str, names) -> dict | None:
    from moves_0155 import cause
    from relation_0156_score import outcome, versus
    new, old = d / f"reg0159_r{set_id}_{T}.jsonl", LOGS / f"reg0155_r{set_id}_stage_{T}.jsonl"
    qs, _path = _set(set_id)
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    v = versus(qs, str(new), str(old), names)
    ro, rn = rows(old), rows(new)
    changes, listed = collections.Counter(), []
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
    return {"versus": v, "holds": not v["right_there_not_here"] and not v["wrong_here_not_there"],
            "changes_by_cause": dict(changes), "changes": listed}


def part_place_0158(d: pathlib.Path) -> dict | None:
    new, old = d / f"reg0159_r0158_place_{T}.jsonl", LOGS / f"acc0158_new_{T}.jsonl"
    qs, _path = _set("0158")
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    ro, rn = rows(old), rows(new)
    changed, reason_only = [], []
    for i, (text, r) in rn.items():
        b = ro[i][1]
        if b.get("answer") != r.get("answer"):
            changed.append({"id": i, "text": text, "was": [b.get("answer"), b.get("reason")],
                            "now": [r.get("answer"), r.get("reason")]})
        elif b.get("reason") != r.get("reason"):
            reason_only.append({"id": i, "text": text, "was": b.get("reason"), "now": r.get("reason")})
    return {"against": old.name, "rows": len(rn), "changed": changed, "reason_only": reason_only,
            "holds": not changed and not reason_only}


def main(argv=None) -> int:
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="the worktree's validation/logs")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    d, names = pathlib.Path(a.dir), Store().names
    out = {"0155's 206 against its one read": part_0155(d, names)}
    for s in ("0157", "0158"):
        out[f"{s}'s set against 0155's stage read"] = part_relation(d, s, names)
    out["0158's set, the placement flags alone, against acc0158_new"] = part_place_0158(d)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        if v is None:
            print(f"{k}: not read yet")
            continue
        brief = {x: (len(y) if isinstance(y, list) else y) for x, y in v.items() if x not in ("versus", "current_rows")}
        if "versus" in v:
            brief.update({x: f"{len(y)}: {y[:8]}" for x, y in v["versus"].items() if x != "read"})
        print(f"{k}: {brief}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
