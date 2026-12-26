"""validation/regression_0162.py -- order 0162's regression (its Acceptance), row by row on the answer and the reason,
on reads made from a clean worktree at the build to be frozen (the run script's jobs ``off_*`` and ``on_*``):

Each read is set beside the latest read of its set at the build before this order (Cowork, 2026-12-25 23:37), so
that only 0162's change can show: 0160's acceptance reads of the 375 (`acc0160_<arm>`, at `f7a2ad71`), and 0160's
regression reads of the 320, the 430 and the 206 (`reg0160_*`, at `35fba097`). The older reads of the 320 and the 430
(`fr0159_stage`, `acc0158_new`) are reported beside them, each changed row named, no line.

- **with ``CB_FIRST_ASK`` off: no row changes** (a refusal whose reason alone changed breaks it too):
  - 0160's 375 in each arm (`bench_0162 --flag-off`) against `acc0160_<arm>`;
  - 0159's 320 with its stage (`bench_fr_0159`) against `reg0160_off_a0159`;
  - 0158's 430 with the two placement flags alone (`bench_relation_0158 --arm new`) against `reg0160_off_r0158`;
- **with it on: no right answer lost and no new wrong; the rows that change, each with its cause:**
  - 0160's 375 in each arm (`bench_0162`) against `acc0160_<arm>`, both scored by `score_0162`;
  - 0159's 320 and 0158's 430, as above with the flag set, against the same reads as with it off;
  - 0155's 206 with 0160's stage arm and the flag against 0160's read of it (`reg0160_on_t0155`): 0155's two kills
    hold (a wrong current value 0; an ended fact said in the present 0), and no current row is read as the past.

The cause of a change is read offline (no rule re-run) from the turn's history record in the flag-off read and the
flag-on read at the same build: the flag-off read equals the earlier read on every row's answer and reason (the
first line), so the two differ by the flag alone. The bench's rows do not keep the plan's translations (`aliased`);
the history does. In order:

- the seed changed (compared without case): "Zuiho Yamaguchi s" to "Zuiho Yamaguchi" is rule 2, the possessive; a
  longer seed holding the old one's words ("Peck" to "Ged Peck", "Robert" to "Robert Stinson") is rule 3, the longer run; else both;
- the plan or its translations changed: rule 1, the split ("date" to P585's "occurred on" off; "date of birth" to
  "birth date" on);
- off, the fetch learned a fact and the walk found nothing; on, the walk found it: rule 4, the replan;
- off, the seat's program named a slot the question did not have (``emit_error: unknown slot``): rule 3, the slots
  the seat was given (written after the reads were seen: one row, listed);
- else the two reasons. A part with no flag-off read at its build (0155's 206) reads the rows' own records.

A part whose read is not all there yet is skipped. Written after the reads were seen (Cowork, 23:37's rule on
baselines applied; the attribution was first keyed on fields the rows do not keep, and is counted in the Report).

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
BASE = {"320": f"reg0160_off_a0159_{T}.jsonl", "430": f"reg0160_off_r0158_{T}.jsonl"}      # 0160's, at 35fba097
OLDER = {"320": f"fr0159_stage_{T}.jsonl", "430": f"acc0158_new_{T}.jsonl"}             # reported, no line


def _s(x) -> str:
    return " ".join(str(x or "").casefold().split())


def cause(o: dict, w: dict) -> str:
    """`o`, `w`: one turn's record with the flag off and on, at the same build (the history's, else the row's)."""
    so, sw = _s(o.get("seed")), _s(w.get("seed"))
    if so != sw:
        if so.endswith(" s") and so[:-2] == sw:
            return "the seed: the possessive (rule 2)"
        if so and f" {so} " in f" {sw} " and len(sw) > len(so):
            return "the seed: the longer run (rule 3)"
        return "the seed (rules 2 and 3)"
    if (o.get("plan"), o.get("aliased")) != (w.get("plan"), w.get("aliased")):
        return "the split (rule 1)"
    if not o.get("trace") and w.get("trace") and any(x.get("status") == "accepted" for x in o.get("learned") or []):
        return "the replan (rule 4)"
    if str(o.get("reason") or "").startswith("emit_error: unknown slot"):
        return "the seat's slots (rule 3)"
    return f"other: {o.get('reason')} -> {w.get('reason')}"


def history(path: pathlib.Path) -> dict:
    """{question: its last turn's record} from a read's history beside it; {} when there is none."""
    h = path.with_name(path.name.replace(".jsonl", ".history.jsonl"))
    return {d.get("question"): d for d in map(json.loads, h.open(encoding="utf-8"))} if h.exists() else {}


def changes(qs: dict, ro: dict, rn: dict, names, verdict, ho: dict | None = None, hn: dict | None = None) -> dict:
    by, listed, lost, wrong = collections.Counter(), [], [], []
    ho, hn = ho or {}, hn or {}
    for i, (text, r) in rn.items():
        b = ro[i][1]
        if (b.get("answer"), b.get("reason")) == (r.get("answer"), r.get("reason")):
            continue
        was, now = verdict(qs[i], b, names), verdict(qs[i], r, names)
        why = cause(ho[text], hn[text]) if text in ho and text in hn else cause(b, r)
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


def part_on(new: pathlib.Path, old: pathlib.Path, qs: dict, names, verdict, off: pathlib.Path | None = None) -> dict | None:
    """`off`: the flag-off read of the same set at the same build, whose history the causes are read against."""
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    ho = history(off) if off is not None and off.exists() else {}
    return {"against": old.name, "causes_against": off.name if ho else "the rows' own records",
            **changes(qs, rows(old), rows(new), names, verdict, ho, history(new) if ho else {})}


def part_on_375(d: pathlib.Path, arm: str, names) -> dict | None:
    import score_0162 as S
    qs = _qs("$CUBBY_DATASETS/benches/event_0160/acceptance/set.jsonl")
    return part_on(d / f"reg0162_on_a0160{arm}_{T}.jsonl", LOGS / f"acc0160_{arm}_{T}.jsonl", qs, names,
                   lambda q, rec, n: S.score_row(q, rec, n)["outcome"], d / f"reg0162_off_a0160{arm}_{T}.jsonl")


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
    for k, n, new in (("320", 320, f"reg0162_off_a0159_{T}.jsonl"), ("430", 430, f"reg0162_off_r0158_{T}.jsonl")):
        out[f"flag off: the {k}, against {BASE[k][:-17]}"] = unchanged(d / new, LOGS / BASE[k], n)
        older = unchanged(d / new, LOGS / OLDER[k], n)
        out[f"reported, no line: the {k} flag off, against {OLDER[k][:-17]}"] = None if older is None else {
            **older, "holds": None}
    for a in ARMS:
        out[f"flag on: 0160's 375, {a}"] = part_on_375(d, a, names)
    out["flag on: 0159's 320, the stage"] = part_on(
        d / f"reg0162_on_a0159_{T}.jsonl", LOGS / BASE["320"],
        _qs("$CUBBY_DATASETS/benches/fr_0159/acceptance/set.jsonl"), names,
        lambda q, rec, n: F.score_row(q, rec, n)["outcome"], d / f"reg0162_off_a0159_{T}.jsonl")
    out["flag on: 0158's 430, the placement flags"] = part_on(
        d / f"reg0162_on_r0158_{T}.jsonl", LOGS / BASE["430"], qset("0158"), names,
        lambda q, rec, n: (lambda o: o.get("answer", o.get("made")))(outcome(q, rec, n)), d / f"reg0162_off_r0158_{T}.jsonl")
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
