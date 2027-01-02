"""validation/score_0186.py -- order 0186's count on one read of its set in one arm, frozen before any read (item 3;
Cowork, 2026-12-31 12:18: "in 0181's row form, 'wrong' also when `fetched_for` names no item").

- **Each row as 0181 scores it** (`score_0181.score_row`): the values said, each against the store's truth for the
  row's item; right, partial (a part of the date, matching), refused with its reason. A set row is 0181's form, with
  `kind`, the kind of name (one initial, two or more initials, a hyphenated part, a comma with a title or an ordinal,
  plain names as the control).
- **A certified value that isn't the store's** (0181's "changed" or "wrong") is judged by the item the record says it
  was read for (`rec["fetched_for"]`, order 0186 item 1):
  - "changed" when it was fetched (`how` "fetch") or read by id (`how` "id_read") for the row's item alone
    (`items` == [the row's `qid`]): 0160's reading, kept;
  - "wrong" otherwise: another item, two items behind one fact, a world's own item (the store disagreeing with
    itself is not a fetch), no item, or no `fetched_for`. A certified wrong is a kill. 0181's own "changed" (a value
    fetched live, whatever the item) no longer stands alone.
  - A part of the date that isn't the store's is judged the same way.
- **By kind, by wording and by both:** right, changed, partial, refused, wrong; refused by reason, by kind. Every
  certified wrong (a kill) with its row. A row with no read is listed.
- **A cut seed not refused by name:** every row whose seed, folded, is a shorter run of the subject's words
  (`count_0186.seed_class`) and whose reason isn't `seed_cut_from_name` is listed (the Acceptance: "where the seed was
  cut the reason names it").
- **With `--off`** (the same arm's read with the flags off): every row right off and not right on (the second kill),
  and the control kind's rows whose outcome moved at all (`--control`, the kind's name in the set; "plain" by default).
- **With `--floors`** (a JSON `{kind: floor}`, pinned by Cowork after the count read): the gate, each kind's right
  answers against its floor and its certified wrongs, which must be 0. Without it, no gate is read.

    python validation/score_0186.py <set.jsonl> <read.jsonl> --arm served|stage|stage_agree|plain [--off <read.jsonl>]
        [--control plain] [--floors floors.json] [--out <score.json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders"),
               str(pathlib.Path(__file__).resolve().parents[1])]
import fr_0159_score as F  # noqa: E402
import score_0181 as S1  # noqa: E402
from count_0186 import seed_class  # noqa: E402

__wiring__ = "STANDALONE"

CERTIFIED_WRONG = S1.CERTIFIED_WRONG
CUT_REASON = "seed_cut_from_name"
FETCHED = ("fetch", "id_read")


def for_the_row(q: dict, rec: dict) -> bool:
    """The record says the value was fetched, or read by id, for the row's item and no other."""
    ff = rec.get("fetched_for") or {}
    return ff.get("how") in FETCHED and list(ff.get("items") or []) == [q.get("qid")]


def score_row(q: dict, rec: dict) -> dict:
    s = S1.score_row(q, rec)
    if not s["values"] or not s["certified"]:
        return s
    mine = "changed" if for_the_row(q, rec) else "wrong"
    at = [mine if a in ("changed", "wrong") else a for a in s["at"]]
    if at == s["at"]:
        return s
    kill = CERTIFIED_WRONG if "wrong" in at else None
    kill = kill or ("a turn ending in an internal slot" if s.get("slot_in_reason") else None)
    outcome = ("wrong" if "wrong" in at else "right" if set(at) == {"right"} else
               "partial" if set(at) == {"partial"} else "changed" if set(at) <= {"right", "changed", "held"} and
               "changed" in at else "+".join(sorted(set(at))))
    return {**s, "at": at, "kill": kill, "outcome": outcome}


def kind(s: dict) -> str:
    if s["outcome"] in ("right", "partial", "changed"):
        return s["outcome"]
    if s["outcome"] == "wrong" or s["kill"] == CERTIFIED_WRONG:
        return "wrong"
    return "refused" if s["outcome"].startswith("refused") else s["outcome"]


def score(qs: list, rows: dict, arm: str, off: dict | None = None, control: str = "plain",
          floors: dict | None = None) -> dict:
    by_kind, by_both, why = (collections.defaultdict(collections.Counter) for _ in range(3))
    out = {"arm": arm, "kills": [], "lost": [], "control_moved": [], "cut_not_named": [], "no_read": [], "rows": {}}
    for q in qs:
        d = rows.get(q["id"])
        k_name = q.get("kind") or "(none)"
        if d is None:
            by_kind[k_name]["no read"] += 1
            out["no_read"].append(q["id"])
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        k = kind(s)
        for c in (by_kind[k_name], by_kind["(all)"], by_both[f"{k_name} | {q['cls']}"]):
            c[k] += 1
        row = {"id": q["id"], "kind": k_name, "cls": q["cls"], "values": s["values"], "reason": s["reason"]}
        if k == "refused":
            why[k_name][str(s["reason"]).split(":")[0]] += 1
        if s["kill"] == CERTIFIED_WRONG:
            out["kills"].append({**row, "why": s["kill"], "fetched_for": d["rec"].get("fetched_for")})
        if seed_class(d["rec"].get("seed"), q.get("subj") or "") == "cut" and \
                not str(s["reason"] or "").startswith(CUT_REASON):
            out["cut_not_named"].append({**row, "outcome": s["outcome"]})
        o = off.get(q["id"]) if off is not None else None
        if o is not None:
            so = score_row(q, o["rec"])
            if so["outcome"] == "right" and s["outcome"] != "right":
                out["lost"].append({**row, "off": so["outcome"], "on": s["outcome"]})
            if k_name == control and so["outcome"] != s["outcome"]:
                out["control_moved"].append({**row, "off": so["outcome"], "on": s["outcome"]})
    out["kinds"] = {c: dict(v) for c, v in sorted(by_kind.items())}
    out["by_kind_wording"] = {c: dict(v) for c, v in sorted(by_both.items())}
    out["refused"] = {c: dict(v) for c, v in sorted(why.items())}
    out["gate"] = None if floors is None else {
        k: {"right": by_kind[k]["right"], "floor": f, "about_another_item": sum(x["kind"] == k for x in out["kills"]),
            "met": by_kind[k]["right"] >= f and not any(x["kind"] == k for x in out["kills"])}
        for k, f in floors.items()}
    out["times_s"] = round(sum(d.get("t_s") or 0 for d in rows.values()), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=("served", "stage", "stage_agree", "plain"))
    ap.add_argument("--off", help="the same arm's read with the flags off")
    ap.add_argument("--control", default="plain", help="the control kind's name in the set")
    ap.add_argument("--floors", help="a JSON {kind: floor}, pinned by Cowork after the count read")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs, rows = F.load(a.set, a.read)
    off = F.load(a.set, a.off)[1] if a.off else None
    floors = json.loads(pathlib.Path(a.floors).read_text(encoding="utf-8")) if a.floors else None
    out = score(qs, rows, a.arm, off=off, control=a.control, floors=floors)
    p = pathlib.Path(a.out) if a.out else pathlib.Path(a.read).with_suffix(".score0186.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "kinds", "refused", "gate")}, indent=1, ensure_ascii=False))
    print("kills:", len(out["kills"]), "| cut, not named:", len(out["cut_not_named"]), "| lost to the flags:",
          len(out["lost"]) if off is not None else "(no --off)", "| control moved:",
          len(out["control_moved"]) if off is not None else "(no --off)", "| no read:", len(out["no_read"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
