"""Order 0106 part C, step 5: the held short-input pools scored against Cowork's blind read (counts only).

Reads the four hashed pools (`chat_0106_short/pools/`), Cowork's codes of every spoken reply
(`_cowork/cowork_read_0106_<hash>.json`: G good, F not finished, W who is who, R false of record, S said before,
N does not answer; a turn may carry two), the key (`_key_0106.json`, opened after the read was saved) and the set's
intents and languages (`short_set.jsonl`). Writes, by seat, today's chooser against the chosen scorer:
- **the gate:** spoken good (pick - today >= 12 on talk_v3a and on A; kill at <= 3 on both);
- **the guards:** the safe line said (pick - today <= 3), spoken replies coded W and R (pick <= today);
- **reported:** by intent, by language, turn 1 (the same four drafts in both arms) apart from later turns, and on
  turn 1 the paired turns where one arm is good and the other is not.

  python validation/score_0106.py [--dir <chat_0106_short>] [--log <json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

__wiring__ = "STANDALONE"

SEATS = ("v3a", "A")
GATE, KILL, SAFE_MARGIN = 12, 3, 3


def rows(pool: list[dict], read: dict, meta: dict) -> list[dict]:
    """One row a turn: id, n, lang, intent, code, safe."""
    out = []
    for conv in pool:
        for n, t in enumerate(conv["turns"], 1):
            key = f"{conv['id']}.{n}"
            m = meta[key]
            out.append({"id": key, "n": n, "lang": m["lang"], "intent": m["intent"],
                        "code": str(read[key]), "safe": bool(t.get("spoke_safe"))})
    return out


def count(rs: list[dict]) -> dict:
    return {"turns": len(rs), "good": sum(r["code"] == "G" for r in rs), "safe": sum(r["safe"] for r in rs),
            "W": sum("W" in r["code"] for r in rs), "R": sum("R" in r["code"] for r in rs)}


def split(rs: list[dict], by) -> dict:
    groups = collections.defaultdict(list)
    for r in rs:
        groups[by(r)].append(r)
    return {k: count(v) for k, v in sorted(groups.items())}


def verdict(delta: dict) -> str:
    if all(d >= GATE for d in delta.values()):
        return "pass"
    if all(d <= KILL for d in delta.values()):
        return "kill"
    return "between"


def score(arms: dict[str, list[dict]]) -> dict:
    """``arms``: '<seat>_today' / '<seat>_pick' -> rows. The gate, the guards and the splits."""
    res = {"seats": {}, "gate": {}, "guards": {}}
    for seat in SEATS:
        today, pick = arms[f"{seat}_today"], arms[f"{seat}_pick"]
        a, b = count(today), count(pick)
        res["gate"][seat] = b["good"] - a["good"]
        res["guards"][seat] = {"safe": b["safe"] - a["safe"] <= SAFE_MARGIN, "W": b["W"] <= a["W"], "R": b["R"] <= a["R"]}
        first = {r["id"]: r for r in today if r["n"] == 1}
        pairs = [(first[r["id"]]["code"] == "G", r["code"] == "G") for r in pick if r["n"] == 1]
        res["seats"][seat] = {
            "today": a, "pick": b,
            "by_turn": {"today": split(today, lambda r: "turn1" if r["n"] == 1 else "later"),
                        "pick": split(pick, lambda r: "turn1" if r["n"] == 1 else "later")},
            "by_lang": {"today": split(today, lambda r: r["lang"]), "pick": split(pick, lambda r: r["lang"])},
            "by_intent": {"today": split(today, lambda r: r["intent"]), "pick": split(pick, lambda r: r["intent"])},
            "turn1_pairs": {"pick_only_good": sum(p and not t for t, p in pairs),
                            "today_only_good": sum(t and not p for t, p in pairs),
                            "both_good": sum(t and p for t, p in pairs)}}
    res["verdict"] = verdict(res["gate"])
    res["guards_hold"] = all(all(g.values()) for g in res["guards"].values())
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default="")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import data_dir
    D = pathlib.Path(a.dir or data_dir("chat_0106_short"))
    key = json.load(open(D / "_key_0106.json", encoding="utf-8"))
    meta = {}
    for conv in (json.loads(l) for l in open(D / "short_set.jsonl", encoding="utf-8")):
        for n, t in enumerate(conv["turns"], 1):
            meta[f"{conv['id']}.{n}"] = {"lang": conv["lang"], "intent": next(x for x in t["tags"] if x != "short")}
    arms = {}
    for h, name in key.items():
        pool = [json.loads(l) for l in open(D / "pools" / f"pool_{h}.jsonl", encoding="utf-8")]
        read = json.load(open(D / "_cowork" / f"cowork_read_0106_{h}.json", encoding="utf-8"))["turns"]
        arms[name] = rows(pool, read, meta)
    res = {"order": "0106", "pools": key, **score(arms)}
    for seat in SEATS:
        s = res["seats"][seat]
        print(seat, "today", s["today"], "| pick", s["pick"], "| +", res["gate"][seat], res["guards"][seat],
              "| turn 1 pairs", s["turn1_pairs"])
    print("verdict", res["verdict"], "guards hold", res["guards_hold"])
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
