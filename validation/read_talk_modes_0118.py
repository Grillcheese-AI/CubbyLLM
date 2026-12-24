"""Order 0118's read of ``talk_modes_0118.py``'s turns: counts and times only (no question, no reply).

Set A (0054's questions through `/turn`): right / unmatched / refused per mode and whether every question's verdict and
certified part are the same in the three modes. Set B (the paraphrased turns): the certified part the same in every
mode; direct's paraphrase events and talk-seat calls on fact turns (the kill: any); chatty says the paraphrase exactly
where the guard kept it and the answer elsewhere; unset says the answer (today). The line: on set B's answered fact
turns, direct's mean turn time under chatty's by at least the talk seat's mean paraphrase time on the same turns.
Reported: mean and p95 turn time per mode on both sets; the share of chatty paraphrases the guard refused.

  python validation/read_talk_modes_0118.py --out validation/logs/talk_modes_0118_<date>.json

Wired: STANDALONE (a measurement's read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
IN = ROOT / "validation" / "logs" / "_talk_modes_0118"
MODES = ("unset", "direct", "chatty")
FACT = ("ask", "task", "self")

__wiring__ = "STANDALONE"


def times(xs: list[float]) -> dict:
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    return {"n": len(s), "mean_s": round(statistics.fmean(s), 4), "p95_s": round(s[min(len(s) - 1, int(0.95 * len(s)))], 4)}


def load(which: str) -> list[dict]:
    p = IN / f"turns_{which}.jsonl"
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()] if p.exists() else []


def common(rows: list[dict]) -> dict:
    same = [r for r in rows if len({r["modes"][m]["cert"] for m in MODES}) == 1]
    fact = [(r, m) for r in rows for m in ("direct",) if r["modes"][m]["kind"] in FACT]
    direct_seat = [r["id"] for r, m in fact if r["modes"][m]["talk_calls"] or r["modes"][m]["para_events"]]
    kinds: dict = {}
    for r in rows:
        k = r["modes"]["unset"]["kind"]
        kinds[k] = kinds.get(k, 0) + 1
    return {"questions": len(rows), "certified_same": len(same), "certified_differ": len(rows) - len(same),
            "turn_kinds": kinds, "direct_fact_turns": len(fact), "direct_fact_turns_calling_the_talk_seat": len(direct_seat),
            "time": {m: times([r["modes"][m]["t_s"] for r in rows]) for m in MODES},
            "warm_time": times([r["warm_s"] for r in rows])}


def set_a(rows: list[dict]) -> dict:
    out = common(rows)
    counts = {m: {} for m in MODES}
    for r in rows:
        for m in MODES:
            v = r["modes"][m]["verdict"]
            counts[m][v] = counts[m].get(v, 0) + 1
    out["verdicts"] = counts
    out["verdict_differs"] = sum(1 for r in rows if len({r["modes"][m]["verdict"] for m in MODES}) > 1)
    out["by_bench"] = {}
    for r in rows:
        b = out["by_bench"].setdefault(r["kind"], {"n": 0, "right": 0, "refused": 0, "unmatched": 0})
        b["n"] += 1
        b[r["modes"]["unset"]["verdict"]] = b.get(r["modes"]["unset"]["verdict"], 0) + 1
    return out


def set_b(rows: list[dict]) -> dict:
    out = common(rows)
    fact = [r for r in rows if all(r["modes"][m]["kind"] in FACT for m in MODES)]
    para = [r for r in fact if "prose_kept" in r["modes"]["chatty"] and r["modes"]["chatty"]["fact_turn"]]
    chatty_ok = [r for r in para if r["modes"]["chatty"]["said_is"] ==
                 ("prose" if r["modes"]["chatty"]["prose_kept"] else "answer")]
    unset_ok = [r for r in para if r["modes"]["unset"]["said_is"] == "answer" or not r["modes"]["unset"]["answered"]]
    tried = [r for r in para if r["modes"]["chatty"]["talk_calls"]]
    answered = [r for r in fact if r["modes"]["chatty"]["answered"] and r["modes"]["direct"]["answered"]]
    d = [r["modes"]["direct"]["t_s"] for r in answered]
    c = [r["modes"]["chatty"]["t_s"] for r in answered]
    p = [r["modes"]["chatty"]["para_s"] for r in answered]
    talk = [r["modes"]["chatty"]["para_s"] / r["modes"]["chatty"]["talk_calls"] for r in answered
            if r["modes"]["chatty"]["talk_calls"]]
    gap = statistics.fmean(c) - statistics.fmean(d) if answered else None
    pm = statistics.fmean(p) if p else None
    diffs = sorted(ci - di for ci, di in zip(c, d))
    out.update({
        "by_kind": {k: sum(1 for r in rows if r["kind"] == k) for k in sorted({r["kind"] for r in rows})},
        "paraphrase_turns": len(para), "chatty_says_as_ruled": len(chatty_ok), "unset_says_the_answer": len(unset_ok),
        "chatty_talk_seat_tried": len(tried),
        "guard_refused_share": round(sum(1 for r in tried if not r["modes"]["chatty"]["prose_kept"]) / len(tried), 4)
        if tried else None,
        "answered_fact_turns": len(answered),
        "speed": {"direct": times(d), "chatty": times(c), "unset": times([r["modes"]["unset"]["t_s"] for r in answered]),
                  "chatty_paraphrase": times(p), "talk_seat_decode": times(talk),
                  "chatty_minus_direct_mean_s": round(gap, 4) if gap is not None else None,
                  "chatty_minus_direct_median_s": round(diffs[len(diffs) // 2], 4) if diffs else None,
                  "line_met": bool(gap is not None and pm is not None and gap >= pm)}})
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    meta = {k: json.load(open(IN / f"{k}.json")) for k in ("draw", "prepare") if (IN / f"{k}.json").exists()}
    a_rows, b_rows = load("a"), load("b")
    import served_preset
    res = {"order": "0118", "sets": meta, "set_a": set_a(a_rows) if a_rows else None, "set_b": set_b(b_rows) if b_rows else None,
           "booted": {w: served_preset.booted(IN / f"turns_{w}.jsonl") for w in ("a", "b")}}   # order 0151
    kill = []
    for name in ("set_a", "set_b"):
        r = res[name]
        if r and (r["certified_differ"] or r["direct_fact_turns_calling_the_talk_seat"] or r.get("verdict_differs")):
            kill.append(name)
    res["kill"] = kill
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
