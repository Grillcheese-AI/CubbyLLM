"""validation/regression_0170.py -- order 0170's regression, row by row: each read made with ``CB_FACT_ROUTE`` (or
without it, the off line) and an earlier read's flags (``bench_0170 --like``) against that read.

The rows are compared as `regression_0166.bench` compares them (the record, then the words the board shows). The line
(0170's Acceptance): **no right answer lost, no new wrong**, every change listed by cause:
- **the route:** the record now carries the route's "a property of a named subject" (the question went to ask);
- **the guard:** the words before were a bare reply (`count_0170.bare`) and are not now;
- **talk drew another draft:** a talk turn before and now whose words differ, the route unmoved (the talk draft is
  sampled: temperature 0.7, seeded by the turn's draw count; found in item 0, Cowork's 13:10 note);
- **a refusal renamed:** no answer before or now, the reason changed (a label added after the first pair's rows were
  seen: 0165's slot check, `7c45e5e7`, as in 0169's regression; it judges nothing);
- **not the rule:** anything else, listed whole.
A right answer lost and a new wrong are counted whatever the cause.

    python validation/regression_0170.py --pair <new read> <old read> --set <set.jsonl> [...] --out <json>

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import count_0170 as C  # noqa: E402
import regression_0166 as G  # noqa: E402

__wiring__ = "STANDALONE"

WHY = "a property of a named subject"          # cubbyllm.reasoning.fact_route.WHY, read from the record


def cause(text: str, subj, rec_now: dict, said_before, said_now, kind_before, kind_now, before=None, now=None) -> str:
    if (rec_now.get("route") or {}).get("why") == WHY:
        return "the route"
    if C.bare(said_before, text, subj) and not C.bare(said_now, text, subj):
        return "the guard"
    if kind_before == kind_now == "chat":
        return "talk drew another draft"
    if before is not None and now is not None and before.get("answer") is None and now.get("answer") is None \
            and before.get("reason") != now.get("reason"):
        return "a refusal renamed"
    return "not the rule"


def annotate(res: dict, new: str, set_path: str | None) -> dict:
    qs = {r["id"]: r for r in G._rows(set_path)} if set_path else {}
    recs = {r["id"]: r.get("rec") or {} for r in G._rows(new)}
    for m in res["moved rows"]:
        q = qs.get(m["id"], {})
        m["cause"] = cause(m.get("text") or "", q.get("subj"), recs.get(m["id"], {}), m.get("said before"),
                           m.get("said now"), m["before"].get("kind"), m["now"].get("kind"), m["before"], m["now"])
    for o in res.get("other words") or []:
        q, rec = qs.get(o["id"], {}), recs.get(o["id"], {})
        o["cause"] = cause(o.get("text") or "", q.get("subj"), rec, o.get("said before"), o.get("said now"),
                           rec.get("kind"), rec.get("kind"))
    res["moved by cause"] = dict(collections.Counter(m["cause"] for m in res["moved rows"]))
    res["other words by cause"] = dict(collections.Counter(o["cause"] for o in res.get("other words") or []))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("NEW", "OLD"))
    ap.add_argument("--set", action="append", default=[], help="each pair's set, in order")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    out = {}
    for i, (new, old) in enumerate(a.pair):
        s = a.set[i] if i < len(a.set) else None
        out[f"{pathlib.Path(new).name} vs {pathlib.Path(old).name}"] = annotate(G.bench(new, old, s), new, s)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(k, {x: v.get(x) for x in ("rows", "the same", "moved", "words only", "moved by cause",
                                         "other words by cause", "right lost", "new wrong")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
