"""validation/typed_read_0139.py -- order 0139 step 3: a set read through the typed binder and the VM, scored as the
read script scores it (``exp_0139_firm.score``), with the lines on run 2.

Each run's folder is copied and read by the nightly run, as ``exp_0139_firm`` does; then every question goes through
``binder.bind`` (the proposer) and ``certify.certify`` on the resident CubeLang VM (the decider). Sockets are refused
for the whole read. Besides the score it counts the binds refused and why, and the proposer of every reply.
Run it from a clean worktree at a commit (Cowork, 2026-12-23).

    python validation/typed_read_0139.py --questions test|dev|dev2|dev3|dev4|file [--file F --sha256 H] --out <log.json>
        [--then none|passages|tiers]     (round 5: (a) none, (b) passages, (c) tiers; (d) is exp_0139_firm.py)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"


def reply(out: dict) -> dict:
    """A certify outcome in the read script's reply shape."""
    def place(p):
        return {"file": p["file"], **({"cell": p["cell"]} if "cell" in p else {"page": p.get("page")})}
    if out["kind"] == "answer":
        return {"kind": "answer", "reply": f"{out['value']}", "at": [place(p) for p in out["places"]], "from": ["typed"]}
    if out["kind"] in ("disagree", "several"):           # several (0149): every candidate that certifies, each placed
        text = " ; ".join(v["value"] for v in out["values"])
        return {"kind": out["kind"], "reply": text, "at": [place(p) for p in out["places"]], "from": ["typed"]}
    return {"kind": "dont_know", "reply": "I don't know.", "at": [], "from": []}


def main(argv=None) -> int:
    import exp_0139_firm as E
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.worlds.firm import binder, certify, nightly, typed_passage
    from cubbyllm.worlds.firm.answer import answer as tiers_answer
    from cubbyllm.worlds.firm.index import FirmIndex
    from cubbyllm.worlds.firm.typed import TypedFirm
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", choices=("dev", "dev2", "dev3", "dev4", "test", "file"), required=True)
    ap.add_argument("--file")
    ap.add_argument("--sha256")
    ap.add_argument("--out", required=True)
    ap.add_argument("--then", choices=("none", "passages", "tiers"), default="none",
                    help="round 5 (Cowork 16:39): (a) none; (b) passages under the typed check where the binder finds "
                         "no thing; (c) today's tiers wherever the typed path refuses")
    ap.add_argument("--firm", default=None, help="a firm's folder holding firm_run1 and firm_run2 (built by "
                    "build_firm_0139.py --out); default validation/firm_0139")
    a = ap.parse_args(argv)
    if a.firm:
        E.FIRM = pathlib.Path(a.firm).resolve()
    if a.questions == "file":
        raw = pathlib.Path(a.file).read_bytes()
        if hashlib.sha256(raw).hexdigest() != a.sha256:
            raise SystemExit("the question file's sha256 is not the one given")
        qs = json.loads(raw.decode("utf-8"))["questions"]
    else:
        src = E.FIRM / {"dev": "dev_questions.jsonl", "dev2": "dev2_questions.jsonl", "dev3": "dev3_questions.jsonl",
                        "dev4": "dev4_questions.jsonl", "test": "questions.jsonl"}[a.questions]
        qs = [json.loads(x) for x in src.read_text(encoding="utf-8").splitlines() if x.strip()]
    session = cc.CubelangSession()
    vm = (lambda source, fn: session.run(source, fn=fn))
    log = {"order": "0139 step 3", "questions": a.questions, "then": a.then, "n": len(qs), "proposer": binder.PROPOSER,
           "fitted_rules": list(binder.FITTED), "n_fitted": len(binder.FITTED),
           "concepts": __import__("os").environ.get("CB_FIRM_CONCEPTS") == "1",
           "lexicon": __import__("os").environ.get("CB_FIRM_LEXICON") == "1", "firm": E.FIRM.name, "runs": {}}
    work = pathlib.Path(tempfile.mkdtemp(prefix="typed0139_"))
    store, root = work / "world" / "firm.sqlite", work / "Firm"
    with E.NoNet() as net:
        for run in ("run1", "run2"):
            if root.exists():
                shutil.rmtree(root)
            shutil.copytree(E.FIRM / f"firm_{run}", root)
            nightly.run(root, store, lambda *_: None)
            idx = FirmIndex(store)
            typed = TypedFirm(idx)
            log.setdefault("widened", {})[run] = dict(typed.widened)     # the lexicon's additions, counted apart
            recs, tally, why = {}, collections.Counter(), collections.Counter()
            for q in qs:
                b = binder.bind(typed, q["q"])
                out = certify.certify(idx, typed, b, vm)
                rec = reply(out)
                if out["kind"] == "dont_know" and a.then == "passages" and out.get("why") == "no_thing":
                    tp = typed_passage.answer(idx, typed, q["q"], vm)
                    if tp["kind"] == "answer":
                        out, rec = tp, {"kind": "answer", "reply": f"{tp['value']} (\"{tp['text']}\")",
                                        "at": tp["places"], "from": ["passage"]}
                elif out["kind"] == "dont_know" and a.then == "tiers":
                    rec = dict(tiers_answer(idx, q["q"], "fr" if q.get("lang") == "fr" else "en"))
                    out = {**out, "proposer": "today's tiers"} if rec["kind"] != "dont_know" else out
                rec["score"] = E.score(q, rec, run)
                rec["why"], rec["proposer"], rec["across"] = out.get("why"), out.get("proposer"), bool(out.get("across"))
                recs[q["id"]] = rec
                tally[(q["kind"], rec["score"])] += 1
                if rec["kind"] == "dont_know":
                    why[out.get("why") or "?"] += 1
            idx.close()
            log["runs"][run] = {"tally": {f"{k} {s}": n for (k, s), n in sorted(tally.items())},
                                "refused_by": dict(why), "replies": recs}
            print(run, json.dumps(log["runs"][run]["tally"]), flush=True)
        log["network_attempts"] = net.tries
    r2 = log["runs"]["run2"]["replies"]
    for q in qs:                                         # round 1 has no forms: a cell place makes a cell row
        if "form" not in q and any("cell" in p for p in (q.get("at") or [])):
            q["form"] = "cell"
    N = [q for q in qs if q["kind"] == "answer" and q.get("form") in ("cell", "fact")]
    M = [q for q in qs if q["kind"] in ("disagree", "change") and q.get("form") in ("cell", "fact")]
    r1 = log["runs"]["run1"]["replies"]
    wrong = [q["id"] for q in qs if r2[q["id"]]["score"] == "wrong"]
    wrong += [f"{q['id']} (run 1)" for q in qs if q["kind"] in ("change", "several") and r1[q["id"]]["score"] == "wrong"]
    sev = [q for q in qs if q["kind"] == "several"]
    every = lambda q: sum(len(v["at"]) for v in (q["run2"] if "run1" in q else q["values"]))
    lines = {"several": len(sev), "several_right": sum(r2[q["id"]]["score"] == "right" for q in sev),
             "several_refused": sum(r2[q["id"]]["score"] == "refused" for q in sev),
             "several_same_every_place": sum(r2[q["id"]]["score"] == "right" and len(r2[q["id"]]["at"]) >= every(q)
                                             for q in sev if q.get("same")),
             "N": len(N), "N_right": sum(r2[q["id"]]["score"] == "right" for q in N), "M": len(M),
             "M_right": sum(r2[q["id"]]["score"] == "right" for q in M),
             "absent_dont_know": sum(r2[q["id"]]["score"] == "right" for q in qs if q["kind"] == "absent"),
             "answer_rows_right": sum(r2[q["id"]]["score"] == "right" for q in qs if q["kind"] == "answer"),
             "wrong": wrong, "n65": math.ceil(0.65 * len(N)), "m70": math.ceil(0.70 * len(M)), "n_fitted": len(binder.FITTED)}
    fired = [q for q in qs if r2[q["id"]].get("across")]  # across.py (Cowork 16:19): each firing, and the key's kind
    lines["across_fired"] = len(fired)
    lines["across_on_disagree_rows"] = sum(q["kind"] == "disagree" for q in fired)
    lines["across_on_other_rows"] = sorted(q["id"] for q in fired if q["kind"] != "disagree")   # a wrong bind each
    log["lines"] = lines
    print(json.dumps({k: v for k, v in lines.items()}), flush=True)
    shutil.rmtree(work, ignore_errors=True)
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
