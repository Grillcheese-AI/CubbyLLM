"""exp_0099_tokens -- order 0099's token test: the same greedy tokens with ``CB_FAST_DECODE`` on as off, on the 450M's
seats over a fixed set.

The fixed set is the prompts the seats are given on 0092's 10 held conversations (``exp_0092_addendum.conversations``,
seed 7: 30 user turns), through the server's board turn with 0092's ``cap`` setting (``CB_TALK_CHECKED`` and
``CB_TALK_CAP``): every talk decode's prompt, and the first ``--programs`` (30) prompts of the programs seat. The
conversations give 17 distinct programs prompts; the rest are taken by asking 0083's gen-3 held questions
(``exp_0083_repeat.gen3_rows``, seed 7, in that order) on the same boot, fresh, until the programs prompts reach
``--programs`` (Cowork, 2026-12-04: the order's 30 stand). Each record keeps the set it came from. Each seat
call is caught before it runs (the served call then runs as it would, flag off). Its prompt is decoded greedily
with the flag off and on, under the call's adapter, for the call's ``max_new_tokens``, at 1 row and at 4 rows of
the same prompt. At 1 row the route-5 shortlist picks the tokens when the trunk has a route, and the replay is not
on that path. At 4 rows the full head picks them and the replay is on. Every step is compared. At a step that
differs, both arms' top two scores there are kept (the prefix through the step before, one forward each way).

Line (pre-registered): more than 1 differing step in 1,000 and the options are not turned on.

  <grilly2's python> validation/exp_0099_tokens.py      (grilly2 with the 0099 options first on the path)

Rows: ``validation/logs/_exp_0099_tokens.rows.jsonl`` (ids only, untracked). Summary:
``validation/logs/exp_0099_tokens_<date>.json`` (numbers only).

Wired: STANDALONE (order 0099, the token test).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
SEATS = {"talk": "talk", "programs": "programs"}


def _flag(on: bool) -> None:
    if on:
        os.environ["CB_FAST_DECODE"] = "1"
    else:
        os.environ.pop("CB_FAST_DECODE", None)


def top2(trunk, ids: list, on: bool) -> list:
    """The two best (id, score) after ``ids``, with the options on or off (one forward)."""
    import numpy as np
    from cubbyllm.ops import grilly_seats as ops
    g, model = trunk._grilly, trunk._model
    _flag(on)
    try:
        ctx = ops._fast_options(model, g) if on else None
        with (ctx or _null()), g.no_grad():
            logits = model(g.tensor([ids]), logits_to_keep=1).logits.numpy().reshape(-1)
    finally:
        _flag(False)
    best = np.argsort(-logits)[:2]
    return [[int(i), float(logits[i])] for i in best]


class _null:
    def __enter__(self):
        return {}

    def __exit__(self, *a):
        return False


def compare(trunk, role: str, prompt: list, n_new: int) -> dict:
    """One prompt: greedy off and on at 1 and 4 rows -> the steps compared and the ones that differ."""
    from cubbyllm.ops import grilly_seats as ops
    out = {"role": role, "prompt_len": len(prompt), "new": n_new, "rows": {}}
    with trunk._lock:
        trunk.use(role)
        for rows in (1, 4):
            got = {}
            for on in (False, True):
                _flag(on)
                try:
                    res = ops.generate(trunk._model, [prompt] * rows, n_new, trunk.eos, g=trunk._grilly)
                finally:
                    _flag(False)
                got[on] = [r[len(prompt):] for r in res]
            off, on_ = got[False], got[True]
            steps = max(len(r) for r in off + on_)
            diff = []
            for r in range(rows):
                a, b = off[r], on_[r]
                at = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), None)
                if at is None and len(a) != len(b):
                    at = min(len(a), len(b))
                if at is not None:
                    prefix = prompt + a[:at]
                    diff.append({"row": r, "step": at, "off": top2(trunk, prefix, False),
                                 "on": top2(trunk, prefix, True)})
            out["rows"][rows] = {"steps": steps * rows, "rows_same": off == on_, "diff": diff,
                                 "off": off[0], "on": on_[0]}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--convs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--programs", type=int, default=30)
    ap.add_argument("--web", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from cubby_serve import post
    from exp_0092_addendum import _boot, _cache, conversations
    _flag(False)
    convs = conversations(a.convs, a.seed)
    brain, _, _ = _boot(a, _cache("tokens0099"))
    os.environ.update({"CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1"})
    rows_path = LOGS / "_exp_0099_tokens.rows.jsonl"
    rows_path.write_text("", encoding="utf-8")
    seen, done = set(), []
    import gc
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    trunks = {id(o): o for o in gc.get_objects() if isinstance(o, Cubby450mTrunk)}   # the seats' trunks, however wrapped
    print(f"trunks: {len(trunks)}", flush=True)
    for trunk in trunks.values():
        plain = trunk.generate

        def caught(role, rows, max_new_tokens, *args, _t=trunk, _plain=plain, **kw):
            seat = SEATS.get(role, role)
            key = (role, tuple(rows[0]))
            n_prog = sum(1 for d in done if d["seat"] == "programs")
            if key not in seen and (seat == "talk" or (seat == "programs" and n_prog < a.programs)):
                seen.add(key)
                rec = {"seat": seat, "set": source[0], **compare(_t, role, list(rows[0]), max_new_tokens)}
                done.append(rec)
                with rows_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
                d = sum(len(v["diff"]) for v in rec["rows"].values())
                print(f"{seat:8s} {len(done):3d} new {max_new_tokens:3d} diff {d}", flush=True)
            return _plain(role, rows, max_new_tokens, *args, **kw)
        trunk.generate = caught
    source = ["0092 held conversations"]
    for c, turns in enumerate(convs):
        brain.chat.history, brain.lookup_offer, brain.chat._turns = [], None, 1000 * c
        for text in turns:
            brain.chat.last_draws = None
            post._board_turn(None, brain, text, {})
    from exp_0083_repeat import gen3_rows
    source[0], asked = "0083 gen-3 held questions", 0
    for row in gen3_rows(600, a.seed):
        if sum(1 for d in done if d["seat"] == "programs") >= a.programs:
            break
        brain.chat.history, brain.lookup_offer, brain.chat.last_draws = [], None, None
        post._board_turn(None, brain, row["q"], {})
        asked += 1
    summary = {"order": "0099", "date": datetime.date.today().isoformat(), "convs": len(convs), "gen3_asked": asked,
               "prompts_by_set": {f"{d['seat']}|{d['set']}": sum(1 for e in done if (e["seat"], e["set"]) ==
                                                                  (d["seat"], d["set"])) for d in done},
               "by": {}}
    for seat in ("talk", "programs"):
        for rows in (1, 4):
            recs = [d["rows"][rows] for d in done if d["seat"] == seat]
            steps = sum(r["steps"] for r in recs)
            diffs = [x for r in recs for x in r["diff"]]
            summary["by"][f"{seat}|{rows}"] = {
                "prompts": len(recs), "steps": steps, "differing": len(diffs),
                "per_1000": round(1000 * len(diffs) / steps, 3) if steps else None,
                "diffs": diffs}
    total = sum(v["steps"] for v in summary["by"].values())
    differ = sum(v["differing"] for v in summary["by"].values())
    summary["steps"], summary["differing"] = total, differ
    summary["passes"] = differ * 1000 <= total
    path = pathlib.Path(a.out or LOGS / f"exp_0099_tokens_{summary['date']}.json")
    path.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "by"}), "->", path)


if __name__ == "__main__":
    main()
