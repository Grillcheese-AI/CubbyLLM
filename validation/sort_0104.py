"""Order 0104, steps 5 and the acceptance: the sort of every failed turn, the ceilings, and each gate against the read.

Inputs (all off the repo, in the data root's ``chat_0104_pools/``): the pools (``pool_<name>.jsonl``, the player's
served mode), Cowork's hand read (``_cowork/cowork_read_0104_<name>.json``: per turn ``<conv>.<n>``, one code string
per draft, ``G`` good, else the letters of what fails: F, W, R, S, N) and the gates' verdicts (``gate_verdicts_0104``).

- **Spoken good:** the spoken reply is one of the drafts and that draft reads G (the safe line, or a repaired reply
  that is no draft, is not good).
- **The sort** (each failed turn, the first class that holds): ``seat`` no G among the drafts; ``gate`` a G draft was
  refused by today's checks; ``chooser`` a G draft passed and was not spoken. By kind of turn (the development set's
  tags), turn 1 apart from later turns, English and French apart.
- **G** = failed turns with a G draft / failed turns (the order's line: 50% and 25%).
- **Eight:** on A, a turn has a good draft among eight when the s0 or the s1 pool has one on the same turn id. After
  turn 1 the two pools' conversations differ (each goes on with its own spoken reply): said in the report.
- **Each gate against the read:** the share of bad drafts of its kind it refuses (S for the repeat ledger, R for the
  denial lookup, W for typed bindings) and the share of G drafts it refuses (the line: at least 50% and at most 5%).
  For the denial lookup, today's record check (``CB_CUBBY_RECORD``) on the same R drafts, beside it.

  python validation/sort_0104.py [--pools v3a_s0 curve_A_s0 curve_A2_s0 curve_A_s1] [--log <json>]   (counts only)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

__wiring__ = "STANDALONE"

POOLS = ("v3a_s0", "curve_A_s0", "curve_A2_s0", "curve_A_s1")
GATE_KIND = {"repeat": "S", "denial": "R", "binding": "W"}


def wilson(k: int, n: int) -> list:
    if not n:
        return [0.0, 0.0]
    p, z = k / n, 1.96
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def turn_rows(pool: list[dict], read: dict, tags: dict) -> list[dict]:
    """One row per turn: id, lang, n, tags, codes, spoken good, any good, class (None when spoken good)."""
    out = []
    for conv in pool:
        for n, t in enumerate(conv["turns"], 1):
            tid = f"{conv['id']}.{n}"
            codes = read[tid]
            texts = [(d.get("text") or "").strip() for d in t["drafts"]]
            reply = (t.get("reply") or "").strip()
            spoken = None if t.get("spoke_safe") or reply not in texts else texts.index(reply)
            good = spoken is not None and codes[spoken] == "G"
            g = [i for i, c in enumerate(codes) if c == "G"]
            cls = None
            if not good:
                # the order's step 5: the first class that holds
                cls = "seat" if not g else "gate" if any(t["drafts"][i]["why"] for i in g) else "chooser"
            out.append({"id": tid, "lang": conv["lang"], "n": n, "tags": tags.get(tid, []), "codes": codes,
                        "good": good, "any_good": bool(g), "class": cls, "safe": bool(t.get("spoke_safe"))})
    return out


def summary(rows: list[dict]) -> dict:
    n = len(rows)
    failed = [r for r in rows if not r["good"]]
    k_good, k_any, k_fg = sum(r["good"] for r in rows), sum(r["any_good"] for r in rows), sum(r["any_good"] for r in failed)
    cls = {c: sum(r["class"] == c for r in failed) for c in ("seat", "gate", "chooser")}
    return {"turns": n, "spoken_good": k_good, "spoken_good_ci": wilson(k_good, n), "any_good": k_any,
            "any_good_ci": wilson(k_any, n), "failed": len(failed), "G": f"{k_fg}/{len(failed)}",
            "G_pct": round(100 * k_fg / len(failed), 1) if failed else 0.0, "G_ci": wilson(k_fg, len(failed)),
            "sort": cls, "safe_line": sum(r["safe"] for r in rows)}


def split(rows: list[dict]) -> dict:
    out = {"all": summary(rows), "en": summary([r for r in rows if r["lang"] == "en"]),
           "fr": summary([r for r in rows if r["lang"] == "fr"]),
           "turn 1": summary([r for r in rows if r["n"] == 1]), "later": summary([r for r in rows if r["n"] > 1])}
    kinds = sorted({k for r in rows for k in r["tags"]})
    out["by kind"] = {k: {c: v for c, v in summary([r for r in rows if k in r["tags"]]).items()
                          if c in ("turns", "spoken_good", "failed", "sort", "G")} for k in kinds}
    return out


def eight(rows_a: list[dict], rows_b: list[dict]) -> dict:
    b = {r["id"]: r for r in rows_b}
    four = sum(r["any_good"] for r in rows_a)
    both = sum(r["any_good"] or b[r["id"]]["any_good"] for r in rows_a if r["id"] in b)
    n = len(rows_a)
    return {"turns": n, "four": four, "eight": both, "gain_points": round(100 * (both - four) / n, 1),
            "four_ci": wilson(four, n), "eight_ci": wilson(both, n)}


def gates_vs_read(verdicts: list[dict], read: dict) -> dict:
    out = {}
    for gate, letter in GATE_KIND.items():
        bad = [v for v in verdicts if letter in read[f"{v['id']}.{v['turn'] + 1}"][v["draft"]]]
        good = [v for v in verdicts if read[f"{v['id']}.{v['turn'] + 1}"][v["draft"]] == "G"]
        kb, kg = sum(bool(v[gate]) for v in bad), sum(bool(v[gate]) for v in good)
        out[gate] = {"kind": letter, "bad": len(bad), "bad_refused": kb, "bad_pct": round(100 * kb / len(bad), 1) if bad else None,
                     "bad_ci": wilson(kb, len(bad)), "good": len(good), "good_refused": kg,
                     "good_pct": round(100 * kg / len(good), 1) if good else None, "good_ci": wilson(kg, len(good)),
                     "refused_other": sum(bool(v[gate]) for v in verdicts) - kb - kg,
                     "passes_line": bool(bad) and kb / len(bad) >= 0.5 and (kg / len(good) if good else 0) <= 0.05}
    return out


def record_check_on_R(pool: list[dict], read: dict) -> dict:
    """Today's record check (``CB_CUBBY_RECORD=1``) on the drafts the read codes R."""
    from sft.record_count_0079 import guard_refuses
    n = k = 0
    for conv in pool:
        ctx = []
        for i, t in enumerate(conv["turns"], 1):
            for j, d in enumerate(t["drafts"]):
                if "R" in read[f"{conv['id']}.{i}"][j]:
                    n += 1
                    k += guard_refuses(d["text"], t["user"], list(ctx))[0]
            ctx += [t["user"], t["reply"]]
    return {"R_drafts": n, "record_check_refuses": k}


def dev_tags(path: pathlib.Path) -> dict:
    coarse = lambda k: "about_cubby" if k.startswith("about_cubby") else k  # noqa: E731  (its name, makers, mood...)
    return {f"{r['id']}.{t['n']}": sorted({coarse(k) for k in t.get("tags", [])}) for r in map(json.loads, open(path, encoding="utf-8"))
            for t in r["turns"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pools", nargs="+", default=list(POOLS))
    ap.add_argument("--dir", default="", help="chat_0104_pools (default: the data root's)")
    ap.add_argument("--dev", default="", help="the development set (default: the data root's)")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import data_dir
    D = pathlib.Path(a.dir or data_dir("chat_0104_pools"))
    tags = dev_tags(pathlib.Path(a.dev or data_dir("chat_0079_dev/dev_set.jsonl")))
    verdicts = json.load(open(D / "gate_verdicts_0104.json", encoding="utf-8"))
    res, rows = {"order": "0104"}, {}
    for p in a.pools:
        pool = [json.loads(l) for l in open(D / f"pool_{p}.jsonl", encoding="utf-8")]
        read = json.load(open(D / "_cowork" / f"cowork_read_0104_{p}.json", encoding="utf-8"))["turns"]
        rows[p] = turn_rows(pool, read, tags)
        res[p] = {"turns": split(rows[p]), "gates": gates_vs_read(verdicts[f"pool_{p}"], read),
                  "record_check_on_R": record_check_on_R(pool, read)}
        s = res[p]["turns"]["all"]
        print(f"{p}: spoken good {s['spoken_good']}/{s['turns']} {s['spoken_good_ci']}, any good {s['any_good']}, "
              f"G {s['G']} = {s['G_pct']}% {s['G_ci']}, sort {s['sort']}, safe {s['safe_line']}")
        for g, v in res[p]["gates"].items():
            print(f"   {g}: bad {v['bad_refused']}/{v['bad']} ({v['bad_pct']}%), good {v['good_refused']}/{v['good']} "
                  f"({v['good_pct']}%), other {v['refused_other']}, line {'passed' if v['passes_line'] else 'not passed'}")
        print("   record check on R:", res[p]["record_check_on_R"])
    if "curve_A_s0" in rows and "curve_A_s1" in rows:
        res["eight_on_A"] = eight(rows["curve_A_s0"], rows["curve_A_s1"])
        print("eight on A:", res["eight_on_A"])
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
