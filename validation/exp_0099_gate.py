"""exp_0099_gate -- order 0099: 0092's talk gate read again with ``CB_TALK_CAP`` and ``CB_FAST_DECODE``, with 4 drafts
and with 2.

The same 10 held conversations (seed 7, 30 user turns), boot and board turn as ``exp_0092_talkcap`` (its ``run`` loop,
the order rotating conversation by conversation, each conversation afresh with the same draw seeds), in three
settings:
- ``off4``: ``CB_TALK_CHECKED`` and ``CB_TALK_CAP``, 4 drafts, ``CB_FAST_DECODE`` off (the reference);
- ``fast4``: the same with ``CB_FAST_DECODE=1``;
- ``fast2``: ``fast4`` with 2 drafts (``sheet_checks.DRAWS = 2``, set here: the served code is not changed).
Each talk row keeps its time, its decode's steps and the reply's checks (0092's: the sheet's, too long, mid-sentence).

Line (the order's): at most 1.5 s at the median and 3 s at the 90th percentile; the passes through the checks are
reported beside the time.

  <grilly2's python> validation/exp_0099_gate.py --run      (grilly2 with the 0099 options first on the path)
  <grilly2's python> validation/exp_0099_gate.py --report

Rows: ``validation/logs/_exp_0092_0099gate.rows.jsonl`` (untracked). ``--report`` ->
``validation/logs/exp_0099_gate_<date>.json``: numbers only.

Wired: STANDALONE (order 0099).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
import exp_0092_talkcap as tc  # noqa: E402
from exp_0092_addendum import chat_summary  # noqa: E402
from exp_0092_serving import LOGS, pct, rows_file  # noqa: E402

BASE = {"CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1"}
SETTINGS = {"off4": (BASE, 4), "fast4": ({**BASE, "CB_FAST_DECODE": "1"}, 4),
            "fast2": ({**BASE, "CB_FAST_DECODE": "1"}, 2)}
FLAGS = (*tc.FLAGS, "CB_FAST_DECODE")
ARM = "0099gate"


def _set(setting: str) -> None:
    from cubbyllm.speech import sheet_checks
    env, draws = SETTINGS[setting]
    for k in FLAGS:
        os.environ.pop(k, None)
    os.environ.update(env)
    sheet_checks.DRAWS = draws


def run(a) -> None:
    from cubbyllm.speech import sheet_checks
    keep = sheet_checks.DRAWS
    tc.SETTINGS, tc.FLAGS, tc._set = SETTINGS, FLAGS, _set      # 0092's loop over this order's settings
    tc.rows_file = lambda arm: rows_file(ARM)                  # and into this order's rows, not 0092's
    tc._cache = (lambda c: lambda arm: c(ARM))(tc._cache)
    try:
        tc.run(a)
    finally:
        sheet_checks.DRAWS = keep


def report(out: str | None) -> dict:
    lines = [json.loads(x) for x in rows_file(ARM).open(encoding="utf-8")]
    head, rows = lines[0]["head"], [x for x in lines[1:] if "setting" in x]
    rep = {"order": "0099", "head": head}
    for s in SETTINGS:
        rs = [r for r in rows if r["setting"] == s]
        talk = [r for r in rs if r["cortex"] == "talk"]
        steps = [((r["times"] or {}).get("decode:talk") or {}).get("steps") for r in talk]
        rep[s] = {**chat_summary(rs), "steps_median": pct([x for x in steps if x], 0.5),
                  "pass_all_checks": sum(tc._passes(r) for r in talk),
                  "sheet_fails": sum(r["checks"]["sheet"] is not None for r in talk),
                  "too_long": sum(r["checks"]["too_long"] is not None for r in talk),
                  "mid_sentence": sum(r["checks"]["mid_sentence"] for r in talk)}
    rep["line"] = {s: {"talk_median_s<=1.5": (rep[s]["talk_median_s"] or 99) <= 1.5,
                       "talk_p90_s<=3": (rep[s]["talk_p90_s"] or 99) <= 3.0} for s in SETTINGS}
    path = pathlib.Path(out or LOGS / f"exp_0099_gate_{head['date']}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rep["line"]), "\n->", path)
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--web", default=None)
    ap.add_argument("--convs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.report:
        report(a.out)
    elif a.run:
        run(a)
    else:
        ap.error("--run or --report")


if __name__ == "__main__":
    main()
