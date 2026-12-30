"""validation/regression_0173.py -- order 0173's regression, row by row: each read with both flags on
(``CB_FACT_ROUTE=1 CB_TALK_ROUTE=1``, `bench_0173`), made like its pinned flags-off baseline (0175's ``reg0175_*``),
against that baseline, as `regression_0170` compares them (`regression_0166.bench`: the record, then the words the
board shows).

The line (0173's Acceptance): **a right answer lost or a new wrong certified, one**, counted whatever the cause. A row
that moves is placed by cause (Cowork, 2026-12-28 09:39: "0170's flag or this one's, from 0170's own reads of the same
sets where they exist"):
- **0170's flag:** the record now carries 0170's route ("a property of a named subject"). With ``--own`` (0170's own
  read of the same set, its flag on), "as in 0170's own read" when that read sent the row the same way, else "not as
  in 0170's own read";
- **this order's flag:** the record now carries one of this order's reasons (a frame in any case, about the person, a
  question to Cubby or of the conversation), or the row went to talk as small talk where before retrieval sent it to
  ask;
- else 0170's own causes (the guard, talk drew another draft, a refusal renamed, not the rule).

    python validation/regression_0173.py --pair <new> <old> --set <set.jsonl> --own <0170's read or -> [...] --out <json>

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import regression_0166 as G  # noqa: E402
import regression_0170 as V  # noqa: E402

__wiring__ = "STANDALONE"


def ours() -> set:
    from cubbyllm.reasoning import talk_route as T
    return {T.WHY_FRAMED, T.WHY_PERSON, T.WHY_TALK, T.WHY_CUBBY}


def _route(rec: dict) -> tuple:
    r = (rec or {}).get("route") or {}
    return (rec or {}).get("kind"), r.get("why")


def placed(cause: str, now: dict, before: dict, own: dict | None, mine: set) -> str:
    """The cause of one moved row: 0170's flag, this order's, or 0170's own label (`cause`)."""
    kind, why = _route(now)
    if why == V.WHY:
        if own is None:
            return "0170's flag"
        return "0170's flag, as in 0170's own read" if _route(own) == (kind, why) else "0170's flag, not as in 0170's own read"
    if why in mine or kind == "own" or (kind == "chat" and _route(before)[1] == "retrieval"):
        return "this order's flag"
    return cause


def one(new: str, old: str, set_path: str, own_path: str | None) -> dict:
    res = V.annotate(G.bench(new, old, set_path), new, set_path)
    now = {r["id"]: r.get("rec") or {} for r in G._rows(new)}
    before = {r["id"]: r.get("rec") or {} for r in G._rows(old)}
    own = {r["id"]: r.get("rec") or {} for r in G._rows(own_path)} if own_path else {}
    mine = ours()
    for m in res["moved rows"]:
        m["cause"] = placed(m["cause"], now.get(m["id"], {}), before.get(m["id"], {}),
                            own.get(m["id"]) if own_path else None, mine)
        m["route before"], m["route now"] = _route(before.get(m["id"], {})), _route(now.get(m["id"], {}))
    res["moved by cause"] = dict(collections.Counter(m["cause"] for m in res["moved rows"]))
    res["own"] = own_path and pathlib.Path(own_path).name
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("NEW", "OLD"))
    ap.add_argument("--set", action="append", required=True, help="each pair's set, in order")
    ap.add_argument("--own", action="append", required=True, help="each pair's 0170 read, or - where none exists")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not len(a.pair) == len(a.set) == len(a.own):
        raise SystemExit("one --set and one --own for each --pair")
    sys.stdout.reconfigure(encoding="utf-8")
    out = {}
    for (new, old), s, own in zip(a.pair, a.set, a.own):
        out[f"{pathlib.Path(new).name} vs {pathlib.Path(old).name}"] = one(new, old, s, None if own == "-" else own)
    total = {"right lost": sum(v["right lost"] for v in out.values()), "new wrong": sum(v["new wrong"] for v in out.values())}
    out = {"total": total, **out}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(total))
    for k, v in out.items():
        if k != "total":
            print(k, {x: v.get(x) for x in ("rows", "the same", "moved", "words only", "moved by cause", "right lost",
                                             "new wrong")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
