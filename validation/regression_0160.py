"""validation/regression_0160.py -- order 0160's regression (its Acceptance), row by row on the answer and the reason,
on reads made from a clean worktree (`run_0160` jobs `reg_*`):

- **flag off, 0159's 320 with the stage** (`bench_fr_0159`, its pinned set) against 0159's one read (`fr0159_stage`):
  no row changes;
- **flag off, 0158's 430 with the two placement flags alone** (`bench_relation_0158 --arm new`) against `acc0158_new`
  (0159's own baseline for it): no row changes;
- **flag on, 0159's 320 with the stage** (`bench_0160 --arm stage --dev`) against `fr0159_stage`: no right answer
  lost, no new wrong (0159's scorer); the rows that change, each with its cause (`cause`);
- **flag on, 0155's 206 with the stage** against 0159's regression read of it (`reg0159_t0155`, the stage): 0155's two kills hold (a wrong
  current value 0; an ended fact said in the present 0), no current row read as the past; the rows that change, by
  cause. (The Acceptance's "0155's two kills hold on the regression": neither the 320 nor the 430 has those classes.)

A refusal whose reason alone changed is listed apart, and breaks a "no row changes" line too. A part whose read is
not all there yet is skipped.

    python validation/regression_0160.py --dir <the worktree's validation/logs> --out <json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
from regression_0155 import LOGS, rows  # noqa: E402
from regression_0159 import _set  # noqa: E402

__wiring__ = "STANDALONE"

T = "2026-12-25"
FOUR = ("place of birth", "date of birth", "place of death", "date of death")
STAGE_ON = {"CB_STATEMENT_TIME": "1", "CB_PLACE_SUBJECT": "1", "CB_PLACE_RELATION": "1", "CB_EVENT_WORDINGS": "1"}


@contextlib.contextmanager
def stage_on():
    old = {k: os.environ.get(k) for k in STAGE_ON}
    os.environ.update(STAGE_ON)
    try:
        yield
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def cause(text: str, b: dict, r: dict, ev) -> str:
    """Which of 0160's rules reaches the question (read offline under the stage and the flag), else 0155's causes."""
    from moves_0155 import cause as cause_0155
    from cubbyllm.reasoning import event_wordings as EW
    from cubbyllm.reasoning.ask_forms import profile_ask
    built = {f for _k, by in EW.FORMS_0160.values() for fs in by.values() for f in fs}
    with stage_on():
        m = ev._match(text)
        if m and m[3] in built:
            return f"a 0160 form: {m[3]}"
        if any(EW.noun(text, rel) for rel in FOUR):
            return "the noun rule (the table's names)"
        if EW.not_names(text) != text:
            return "a name, not an auxiliary"
        if profile_ask(text):
            return "the profile rule"
    return cause_0155(b, r, False)


def unchanged(new: pathlib.Path, old: pathlib.Path, n: int) -> dict | None:
    if not new.exists() or len(rows(new)) < n:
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


def changes(qs: dict, ro: dict, rn: dict, names, ev, verdict) -> dict:
    by, listed, lost, wrong = collections.Counter(), [], [], []
    for i, (text, r) in rn.items():
        b = ro[i][1]
        if (b.get("answer"), b.get("reason")) == (r.get("answer"), r.get("reason")):
            continue
        was, now = verdict(qs[i], b, names), verdict(qs[i], r, names)
        why = cause(text, b, r, ev)
        by[why] += 1
        listed.append({"id": i, "text": text, "cause": why, "was": [b.get("answer"), b.get("reason"), was],
                       "now": [r.get("answer"), r.get("reason"), now]})
        lost += [i] if was == "right" and now != "right" else []
        wrong += [i] if now == "wrong" and was != "wrong" else []
    return {"rows": len(rn), "right_lost": lost, "new_wrong": wrong, "by_cause": dict(by), "changes": listed,
            "holds": not lost and not wrong}


def part_on_320(d: pathlib.Path, names, ev) -> dict | None:
    import fr_0159_score as F
    from cubbyllm.local_paths import expand
    new, old = d / f"reg0160_on_a0159_{T}.jsonl", LOGS / f"fr0159_stage_{T}.jsonl"
    qs = {q["id"]: q for q in map(json.loads, open(expand("$CUBBY_DATASETS/benches/fr_0159/acceptance/set.jsonl"),
                                                   encoding="utf-8"))}
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    out = changes(qs, rows(old), rows(new), names, ev, lambda q, rec, n: F.score_row(q, rec, n)["outcome"])
    return {"against": old.name, **out}


def part_on_206(d: pathlib.Path, names, ev) -> dict | None:
    import fr_0159_score as F
    import tier_0155_score as K
    from relation_0156_score import outcome
    new, old = d / f"reg0160_on_t0155_{T}.jsonl", LOGS / f"reg0159_t0155_{T}.jsonl"   # 0159's read of it, the stage
    qs, _path = _set("0155")
    if not new.exists() or len(rows(new)) < len(qs):
        return None
    out = changes(qs, rows(old), rows(new), names, ev,
                  lambda q, rec, n: (lambda o: o.get("answer", o.get("made")))(outcome(q, rec, n)))
    k = K.score(list(qs.values()), str(new))["classes"]
    kills = {"a wrong current value": sum(k.get(c, {}).get("kill", 0) for c in ("b_current", "h_current")),
             "an ended fact said in the present": sum(k.get(c, {}).get("outcome:present", 0) for c in
                                                      ("b_ended_statements", "b_ended_state", "h_ended_statements",
                                                       "h_ended_state"))}
    cur = F.current_line(list(qs.values()), {i: {"rec": r} for i, (_t, r) in rows(new).items()})
    return {"against": old.name, **out, "kills_0155": kills, "current_rows": cur,
            "holds": out["holds"] and not any(kills.values()) and not cur["read_as_past"]}


def main(argv=None) -> int:
    from loop_wrongs_0150 import Store
    from cubbyllm.reasoning.everyday import EverydayForms
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="the worktree's validation/logs")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    d, names = pathlib.Path(a.dir), Store().names
    with stage_on():
        ev = EverydayForms()
    out = {"flag off: 0159's 320, the stage, against its read": unchanged(
               d / f"reg0160_off_a0159_{T}.jsonl", LOGS / f"fr0159_stage_{T}.jsonl", 320),
           "flag off: 0158's 430, the placement flags, against acc0158_new": unchanged(
               d / f"reg0160_off_r0158_{T}.jsonl", LOGS / f"acc0158_new_{T}.jsonl", 430),
           "flag on: 0159's 320, the stage": part_on_320(d, names, ev),
           "flag on: 0155's 206, the stage": part_on_206(d, names, ev)}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(f"{k}: " + ("not read yet" if v is None else json.dumps(
            {x: (len(y) if isinstance(y, list) else y) for x, y in v.items() if x not in ("current_rows",)},
            ensure_ascii=False)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
