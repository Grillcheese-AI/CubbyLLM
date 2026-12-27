"""validation/regression_0169.py -- order 0169's regression, row by row: each read made with ``CB_DATE_PRECISION`` (or
without it, the off line) and an earlier read's flags (``bench_0169 --like``) against that read.

The rows are compared as `regression_0166.bench` compares them (the record, then the words the board shows). The line
(0169's Acceptance): off, **0 changes**; on, **no right answer lost, no new wrong**, every change listed by cause:
- **the rule** (a change by the rule, not a loss): the answer before was a date finer than the one now, which holds it
  ("1101" now "the 12th century"); with ``--store``, the store's statements of the row's item and property are read
  and the answer now is judged at the store's precision (`score_0169.verdict`): "at" or "coarser" is right;
- **the BC year** (ruling C, Q2): the same date one year apart across the era's line (271 BC now 272 BC);
- **B's path**: the record now carries 0163's note "said at the store's precision" (the walk's answer said as the
  store's);
- **the French form** (words only): the words now say a date in its French form (« le XIIe siècle », « av. J.-C. »);
- **not the rule**: anything else, listed whole.
A right answer lost is counted whatever its cause, except a change by the rule judged right at the store's
precision; a new wrong is a certified answer now that the set's truth (or the store's, for a change by the rule) calls
wrong and did not before.

    python validation/regression_0169.py --pair <new read> <old read> --set <set.jsonl> [...] [--store] --out <json>

Wired: STANDALONE (validation; reads logs, and the store with ``--store``).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import regression_0166 as G  # noqa: E402
import score_0169 as S  # noqa: E402

__wiring__ = "STANDALONE"

FRENCH = re.compile(r"siècle|millénaire|les années \d+0|av\. J\.-C\.")
NOTE = "said at the store's precision"


def _parts(value):
    from cubbyllm.reasoning.worlds_agree_precision import parts
    return parts(value) if value is not None else None


def cause(row: dict, rec: dict) -> str:
    """The cause of a moved row: its answers before and now, and the record now."""
    old, new = row["before"].get("answer"), row["now"].get("answer")
    po, pn = _parts(old), _parts(new)
    if NOTE in (rec.get("worlds_agree") or {}):
        return "B's path"
    if po and pn and pn[1] < po[1]:
        from cubbyllm.reasoning.worlds_agree_precision import meets
        if meets(po, pn):
            return "the rule"
    if po and pn and po[1] == pn[1] == 9 and abs(po[0] - pn[0]) == 1 and min(po[0], pn[0]) <= 0:
        return "the BC year"
    return "not the rule"


def annotate(res: dict, new: str, set_path: str, store=None) -> dict:
    """Each moved row's cause; a change by the rule judged at the store's precision when `store` reads it."""
    qs = {r["id"]: r for r in G._rows(set_path)} if set_path else {}
    recs = {r["id"]: r.get("rec") or {} for r in G._rows(new)}
    lost = wrong = 0
    for m in res["moved rows"]:
        m["cause"] = cause(m, recs.get(m["id"], {}))
        q = qs.get(m["id"], {})
        if m["cause"] in ("the rule", "B's path") and store is not None and q.get("qid") and q.get("pid"):
            st = store(q["qid"], q["pid"])
            m["store statements"] = st
            m["at the store's precision"] = S.verdict(m["now"].get("answer"), st)
            if m["now"].get("verified") and m["at the store's precision"] in ("at", "coarser"):
                m["right lost"], m["new wrong"] = False, False
            elif m["now"].get("verified"):
                m["new wrong"] = m["judged before"] != "wrong"
        lost += bool(m["right lost"])
        wrong += bool(m["new wrong"])
    for o in res.get("other words") or []:
        if FRENCH.search(o.get("said now") or "") and not FRENCH.search(o.get("said before") or ""):
            o["cause"] = "the French form"
    res["moved by cause"] = dict(collections.Counter(m["cause"] for m in res["moved rows"]))
    res["right lost"], res["new wrong"] = lost, wrong
    return res


def store_reader():
    from loop_wrongs_0150 import Store
    from precision_set_0169 import statements
    st = Store()
    return lambda qid, pid: statements(st, qid, pid)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("NEW", "OLD"))
    ap.add_argument("--set", action="append", default=[], help="each pair's set, in order")
    ap.add_argument("--store", action="store_true", help="judge a change by the rule at the store's precision")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    store = store_reader() if a.store else None
    out = {}
    for i, (new, old) in enumerate(a.pair):
        s = a.set[i] if i < len(a.set) else None
        out[f"{pathlib.Path(new).name} vs {pathlib.Path(old).name}"] = annotate(G.bench(new, old, s), new, s, store)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(k, {x: v.get(x) for x in ("rows", "the same", "moved", "words only", "moved by cause", "right lost",
                                         "new wrong")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
