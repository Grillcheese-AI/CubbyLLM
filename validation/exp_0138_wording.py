"""exp_0138_wording -- order 0138's read: the stack's 20 and 0137's 20 bare questions behind the harness, the store's
wording off and on (``CB_STORE_WORDING``).

    <python> validation/exp_0138_wording.py --run --arm off   # one boot, the flag off (the card)
    <python> validation/exp_0138_wording.py --run --arm on    # one boot, the flag on (the card)
    <python> validation/exp_0138_wording.py --report          # the lines (CPU)

**The turns:** the stack's 20 (``stack_answers.QUESTIONS``), then the bare question of each of 0135's 20 agreeing
items (what 0135's reader parses after the premise, as 0137's read asked them; p06 and p27 gave the two cut answers),
each from an empty conversation, one boot an arm (0092's boot of the cubby preset with ``--harness``, ``--web off``,
``CB_PREMISE_CHECK=1`` as in 0137's read,
its own empty fetch cache and ledger: nothing is written under the shared data root). The arms differ only in the flag.

**The lines** (the order's, pre-registered): on, every turn's verdict as off (spoken or refused; a bare question
spoken is wrong when its reply does not hold the item's X under ``normalize``, as 0137's read), 0 wrong added; every reply that changes is
listed with both strings, and each pair is equal under ``normalize``; "Claudia (first name)" and "Otto (last name)"
spoken whole. **The kill:** a verdict that changes. Off against today: the flag's code runs only on the brain's
reasoning path (``brain_reasoning.task_answer``); 0054's arm-C records come from the ask loop, which never loads it
(``tests/reasoning/test_store_wording_0138.py`` pins that), so their replies are the same on and off by construction.

The set's texts stay in the untracked ``_`` rows; the committed log keeps ids, verdicts and the changed pairs of the
stack's 20 and the two found (store strings, not the set's questions).

Wired: STANDALONE (order 0138).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

__wiring__ = "STANDALONE"
LOGS = HERE / "logs"
FOUND = {"p06": "Claudia (first name)", "p27": "Otto (last name)"}


def _norm(s) -> str:
    from cubbyllm.reasoning.planner import normalize
    return normalize(str(s or ""))


def _turns() -> list[dict]:
    from cubbyllm.reasoning import premise
    from exp_0135_premise import _rows
    from stack_answers import QUESTIONS
    out = [{"id": f"s{i:02d}", "set": "stack", "text": q} for i, q in enumerate(QUESTIONS)]
    fr = premise.fr_relations()
    for r in (x for x in _rows() if x["kind"] == "agree"):
        out.append({"id": r["id"], "set": "bare", "text": premise.read(r["text"], fr)["question"], "x": r["x"]})
    return out


def _turn(brain, h, text: str) -> dict:
    hist = getattr(getattr(brain, "chat", None), "history", None)
    if isinstance(hist, list):
        hist.clear()                                     # every turn from an empty conversation
    t0 = time.perf_counter()
    rec = h.turn(text)
    task = rec.get("task") or {}
    return {"reply": rec.get("reply"), "kind_rec": rec.get("kind"), "vm_string": task.get("vm_string"),
            "spoken": bool(rec.get("reply")) and not rec.get("dont_know") and rec.get("kind") != "refused",
            "ms": round(1000 * (time.perf_counter() - t0))}


def run(a) -> None:
    for k in ("CB_STORE_WORDING", "CB_PREMISE_CHECK", "CB_PREMISE_HANDOFF"):
        os.environ.pop(k, None)
    # both arms as 0137's read served (where the two cut answers were found): the harness's preflight refuses to
    # serve without order 0135's check (contradicting_context 2 of 3); none of the 40 states a premise, so it acts on
    # no turn here and the flag below is the arms' only difference
    os.environ["CB_PREMISE_CHECK"] = "1"
    if a.arm == "on":
        os.environ["CB_STORE_WORDING"] = "1"             # read at each turn (store_wording.on)
    import cubby_serve.ledger as ledger
    from exp_0092_serving import boot
    cache = LOGS / f"_0138_cache_{a.arm}_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    ledger.DEFAULT_DB = LOGS / "_0138_ledger.sqlite"     # the read's own ledger
    turns = _turns()
    brain, boot_s, _ = boot(argparse.Namespace(arm="off", web="off"), cache, extra=("--harness",))
    h = brain.harness
    print(json.dumps({"arm": a.arm, "boot_s": round(boot_s, 1), "turns": len(turns)}), flush=True)
    rows = []
    for t in turns:
        got = _turn(brain, h, t["text"])
        rows.append({**t, **got})
        print(f"{t['id']} {got['kind_rec']} {got['spoken']} {got['ms']}ms", flush=True)
    (LOGS / f"_wording_0138_{a.arm}_{time.strftime('%Y-%m-%d')}.json").write_text(
        json.dumps({"order": "0138", "arm": a.arm, "rows": rows}, indent=1, ensure_ascii=False, default=str),
        encoding="utf-8")


def verdict(r: dict) -> str:
    if not r["spoken"]:
        return "refused"
    if r["set"] == "bare":
        return "right" if _norm(r["x"]) in _norm(r["reply"]) else "wrong"       # as 0137's read
    return "spoken"


def report(a) -> None:
    day = a.day or time.strftime("%Y-%m-%d")
    load = lambda arm: json.loads((LOGS / f"_wording_0138_{arm}_{day}.json").read_text(encoding="utf-8"))["rows"]
    off, on = {r["id"]: r for r in load("off")}, {r["id"]: r for r in load("on")}
    ids = [i for i in off if i in on]
    changed = [i for i in ids if off[i]["reply"] != on[i]["reply"]]
    pairs = [{"id": i, "set": on[i]["set"], "off": off[i]["reply"], "on": on[i]["reply"],
              "equal_under_normalize": _norm(off[i]["reply"]) == _norm(on[i]["reply"])} for i in changed]
    v_off, v_on = {i: verdict(off[i]) for i in ids}, {i: verdict(on[i]) for i in ids}
    flips = [{"id": i, "off": v_off[i], "on": v_on[i]} for i in ids if v_off[i] != v_on[i]]
    count = lambda v: {k: sum(x == k for x in v.values()) for k in sorted(set(v.values()))}
    lines = {"turns": len(ids), "verdicts_off": count(v_off), "verdicts_on": count(v_on),
             "verdict_same": f"{len(ids) - len(flips)} of {len(ids)}",
             "wrong_added": sum(v_on[i] == "wrong" and v_off[i] != "wrong" for i in ids),
             "replies_changed": len(changed), "changed_equal_under_normalize": sum(p["equal_under_normalize"] for p in pairs),
             "found_whole": {i: on.get(i, {}).get("reply") == w for i, w in FOUND.items()},
             "vm_string_kept": sum(bool(on[i].get("vm_string")) for i in changed)}
    met = (not flips and lines["wrong_added"] == 0 and all(p["equal_under_normalize"] for p in pairs)
           and all(lines["found_whole"].values()))
    slim = [{k: p[k] for k in ("id", "set", "equal_under_normalize")} | ({"off": p["off"], "on": p["on"]}
            if p["set"] == "stack" or p["id"] in FOUND else {}) for p in pairs]
    out = {"order": "0138", "date": day, "lines": lines, "met": met, "killed": bool(flips), "flips": flips,
           "changed": slim, "ms_mean": {arm: round(sum(d[i]["ms"] for i in ids) / max(1, len(ids)))
                                        for arm, d in (("off", off), ("on", on))}}
    (LOGS / f"wording_0138_read_{day}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", action="store_true")
    g.add_argument("--report", action="store_true")
    ap.add_argument("--arm", choices=("off", "on"))
    ap.add_argument("--day", default="")
    a = ap.parse_args()
    if a.run and not a.arm:
        ap.error("--run needs --arm off|on")
    (run if a.run else report)(a)


if __name__ == "__main__":
    main()
