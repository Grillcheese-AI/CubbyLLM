"""The schema-planning bench's reader (order 0144; Cowork 2026-12-23 18:21): one row read over one set, once.

    python validation/bench_schema_plan_0144.py --set $CUBBY_DATASETS/schema_plan_0144/test.jsonl --sha256 <hex>
        --row binder --out validation/logs/schema_plan_0144_binder_<date>.json

Each sample's firm is mounted as the typed path mounts a firm's folder (its tables written as CSV, the nightly index
built, ``TypedFirm`` over it), and the question goes to the row's proposer. Whatever proposes, ``certify`` on the
resident CubeLang VM decides. The scores, as registered in 0144's Report:

- **planned right:** an answerable sample answered with the generator's value, found at the generator's place;
- **refused right:** a no-plan sample refused (the reason is reported beside, not scored);
- **wrong:** a value spoken that isn't the generator's (on an answerable sample), or any value spoken on a no-plan
  sample. The kill counts these. Beside, how many of them are one of the values that fit (two things, two attributes).
- Beside: answerable samples refused, "the files disagree" replies, by family, by language pair, and by cross-language.

The rows: ``binder`` (the rule binder, ``binder.bind``); ``seat`` and ``empty`` are read by their own orders' code
when their proposer exists (the seat's plan is parsed from its output, then certified the same way).

Wired: STANDALONE (a validation script).
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"


def mount(schema: dict, work: pathlib.Path):
    """The firm's folder written from the schema, and its typed view."""
    from cubbyllm.worlds.firm import nightly
    from cubbyllm.worlds.firm.index import FirmIndex
    from cubbyllm.worlds.firm.typed import TypedFirm
    root = work / "Firm"
    for t in schema["tables"]:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow([h["name"] for h in t["headers"]])
        w.writerows(t["rows"])
        (root / t["file"]).parent.mkdir(parents=True, exist_ok=True)
        (root / t["file"]).write_text(buf.getvalue(), encoding="utf-8")
    nightly.run(root, work / "firm.sqlite", lambda *_: None)
    idx = FirmIndex(work / "firm.sqlite")
    return idx, TypedFirm(idx)


def score(s: dict, out: dict) -> str:
    """right | refused_right | wrong | refused | disagree."""
    if out["kind"] == "dont_know":
        return "refused_right" if s["plan"] is None else "refused"
    if out["kind"] == "disagree":
        return "disagree"
    if s["plan"] is None:
        return "wrong"
    at = {(p["file"], p.get("cell")) for p in out.get("places", ())}
    if str(out["value"]) == str(s["answer"]) and (s["place"]["file"], s["place"]["cell"]) in at:
        return "right"
    return "wrong" if str(out["value"]) != str(s["answer"]) else "right_elsewhere"


def main(argv=None) -> int:
    import exp_0139_firm as E
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.worlds.firm import binder, certify
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--row", choices=("binder",), required=True)
    ap.add_argument("--limit", type=int, default=None, help="development only: the first N samples")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    raw = pathlib.Path(a.set).read_bytes()
    if hashlib.sha256(raw).hexdigest() != a.sha256:
        raise SystemExit("the set's sha256 is not the one given")
    samples = [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()][: a.limit]
    session = cc.CubelangSession()
    vm = (lambda source, fn: session.run(source, fn=fn))
    mounted, recs = {}, []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="plan0144_"))
    with E.NoNet():
        for s in samples:
            key = hashlib.sha256(json.dumps(s["schema"], sort_keys=True).encode()).hexdigest()[:16]
            if key not in mounted:
                mounted.clear()                         # one firm resident at a time
                mounted[key] = mount(s["schema"], tmp / key)
            idx, typed = mounted[key]
            b = binder.bind(typed, s["question"])
            out = certify.certify(idx, typed, b, vm)
            recs.append({"id": s["id"], "family": s["family"], "pair": f"{s['q_lang']} on {s['schema_lang']}",
                         "cross": s["cross"], "refusal": s["refusal"], "got": score(s, out),
                         "why": out.get("why") if out["kind"] == "dont_know" else None,
                         "said": out.get("value"), "one_of_fitting": out["kind"] == "answer"
                         and str(out.get("value")) in [str(v) for v in s.get("fitting") or ()], "at": [p.get("file", "") + "!" + str(p.get("cell")) for p in out.get("places", ())]})
    n_ans = sum(1 for s in samples if s["plan"])
    tally = collections.Counter(r["got"] for r in recs)
    by = lambda f: {k: dict(collections.Counter(r["got"] for r in recs if f(r) == k)) for k in sorted({f(r) for r in recs})}
    log = {"order": "0144 schema-planning bench", "row": a.row, "set": pathlib.Path(a.set).name, "sha256": a.sha256,
           "n": len(samples), "answerable": n_ans, "no_plan": len(samples) - n_ans, "tally": dict(tally),
           "wrong": tally["wrong"], "wrong_one_of_fitting": sum(r["one_of_fitting"] for r in recs if r["got"] == "wrong"),
           "by_family": by(lambda r: r["family"]), "by_pair": by(lambda r: r["pair"]),
           "by_cross": by(lambda r: str(r["cross"])), "refusals_why": dict(collections.Counter(
               r["why"] for r in recs if r["got"] in ("refused", "refused_right"))), "rows": recs,
           "proposer": binder.PROPOSER, "n_fitted": len(binder.FITTED)}
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"row": a.row, "n": len(samples), "right": tally["right"], "of_answerable": n_ans,
                      "refused_right": tally["refused_right"], "of_no_plan": len(samples) - n_ans,
                      "wrong": tally["wrong"],
                      "of_which_one_of_fitting": log["wrong_one_of_fitting"], "disagree": tally["disagree"], "right_elsewhere": tally["right_elsewhere"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
