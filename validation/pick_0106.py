"""Order 0106 part C, step 1: the re-pick bench (host code, no decode). On 0104's four pools, each turn's candidates
are the ones today's chooser ranked (the drafts that passed the checks, a repaired one, and the safe line), each with
the score today's chooser gave it (``scores``, written by the player); a scorer re-orders them and the first is the
spoken reply, read against Cowork's codes (a draft's code; the safe line and a repaired reply are not good).

- **Scorer 0** is the recorded score: it gives back each turn's spoken reply, so the bench reproduces 0104's spoken
  good (47, 89, 79, 70) or says which turns it does not.
- **The pick term** (`cubbyllm.speech.answering`): score + ``weight`` x ``answers(draft, user)``; the safe line gets
  none. As served, the term is added after the body's weighing, so adding it to the recorded score is the same sum.
- **Counted:** spoken good, the safe line said, spoken replies coded W and R (the order's guards), turns changed.

  python validation/pick_0106.py [--weights 0 0.1 0.2 0.3 0.5] [--log <json>]   (counts only)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

__wiring__ = "STANDALONE"

POOLS = ("v3a_s0", "curve_A_s0", "curve_A2_s0", "curve_A_s1")


def pick(turn: dict, weight: float, term) -> str:
    """The first candidate under recorded score + weight x term (the safe line: no term); ties keep today's order."""
    best, best_s = None, None
    for i, s in enumerate(turn["scores"]):
        v = s["score"] + (0.0 if s["safe"] or not weight else weight * term(s["text"], turn["user"]))
        if best_s is None or v > best_s + 1e-12:
            best, best_s = s, v
    return best["text"] if best else turn["reply"]


def bench(pool: list[dict], read: dict, weight: float, term) -> dict:
    out = {"turns": 0, "spoken_good": 0, "safe": 0, "W": 0, "R": 0, "changed": 0, "unscored": 0}
    for conv in pool:
        for n, t in enumerate(conv["turns"], 1):
            codes, texts = read[f"{conv['id']}.{n}"], [d["text"] for d in t["drafts"]]
            out["turns"] += 1
            if not t.get("scores"):
                said, out["unscored"] = t["reply"], out["unscored"] + 1
            else:
                said = pick(t, weight, term)
            safe = any(s["safe"] and s["text"] == said for s in t.get("scores") or []) or (
                t.get("spoke_safe") and said == t["reply"])
            code = codes[texts.index(said)] if said in texts and not safe else ""
            out["spoken_good"] += code == "G"
            out["safe"] += bool(safe)
            out["W"] += "W" in code
            out["R"] += "R" in code
            out["changed"] += said != t["reply"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pools", nargs="+", default=list(POOLS))
    ap.add_argument("--weights", nargs="+", type=float, default=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0])
    ap.add_argument("--dir", default="")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import data_dir
    from cubbyllm.speech.answering import answers
    D = pathlib.Path(a.dir or data_dir("chat_0104_pools"))
    res = {"order": "0106", "term": "answering.answers", "pools": {}}
    for p in a.pools:
        pool = [json.loads(l) for l in open(D / f"pool_{p}.jsonl", encoding="utf-8")]
        read = json.load(open(D / "_cowork" / f"cowork_read_0104_{p}.json", encoding="utf-8"))["turns"]
        res["pools"][p] = {str(w): bench(pool, read, w, answers) for w in a.weights}
        print(p, " | ".join(f"w {w}: good {v['spoken_good']} safe {v['safe']} W {v['W']} R {v['R']} ch {v['changed']}"
                            for w, v in ((w, res["pools"][p][str(w)]) for w in a.weights)))
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
