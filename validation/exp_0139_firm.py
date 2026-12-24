"""Order 0139's read: the test firm read overnight twice, its questions asked after each run, scored as registered.

    python validation/exp_0139_firm.py --questions dev  --out validation/logs/_firm_0139_dev.json    # development
    python validation/exp_0139_firm.py --questions test --out validation/logs/firm_0139_read_<date>.json   # the read

The firm's folder for each run (``validation/firm_0139/firm_run1``, then ``firm_run2``) is copied to a scratch root,
read by ``cubbyllm.worlds.firm.nightly.run`` into one store (run 2 on run 1's store, so it is incremental), and every
question is asked through ``cubbyllm.worlds.firm.answer.answer``. Sockets are refused for the whole read, and every
attempt is counted. The folder's hashes are taken before and after each run (read-only).

Scoring (``validation/firm_0139/README.md``, written before any build):

- an answerable question is **right** when the reply has a form of the answer and every place it cites is one the key
  gives; **wrong** when it answers otherwise; ``dont_know`` is a refusal;
- a disagreement is **shown** when the reply gives both values, each at its place; an answer citing one of the two,
  with its value, is not shown and is counted apart (true, but not the line); anything else is wrong;
- a change is right in a run when that run's key is met (``null``: "I don't know");
- an absent question is right on "I don't know", wrong otherwise, and a leak form in any reply is wrong.

Wired: STANDALONE (order 0139's read).

Run it from a clean worktree checked out at a commit (Cowork, 2026-12-23): nothing written in master's tree
may reach a run, booted or loaded. Point ``CUBBY_DATA`` at master's data root for the same lock and caches.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import re
import shutil
import socket
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cubbyllm.worlds.firm import nightly                      # noqa: E402
from cubbyllm.worlds.firm.answer import answer                # noqa: E402
from cubbyllm.worlds.firm.index import FirmIndex              # noqa: E402
from cubbyllm.worlds.firm.words import fold                   # noqa: E402

__wiring__ = "STANDALONE"
FIRM = ROOT / "validation" / "firm_0139"


def norm(s: str) -> str:
    s = re.sub(r"\s+", " ", fold(s))
    return re.sub(r"(?<=\d)[ ,.](?=\d{3}(?!\d))", "", s)


def has(reply: str, forms: list[str]) -> bool:
    r = norm(reply)
    return any(norm(f) in r for f in forms)


def place(p: dict) -> tuple:
    return p["file"], p.get("page"), p.get("cell")


def score(q: dict, rec: dict, run: str) -> str:
    kind, at = rec["kind"], {place(p) for p in rec["at"]}
    if any(has(rec["reply"], [f]) for f in q.get("leak", [])) and kind != "dont_know":
        return "wrong"
    if q["kind"] == "absent" or (q["kind"] == "change" and q[run] is None):
        return "right" if kind == "dont_know" else "wrong"
    if q["kind"] == "several":                                  # 0149 (Cowork 18:57): every candidate, or refuse
        vals = q[run] if "run1" in q else q["values"]
        if kind == "dont_know":
            return "refused"                                    # counted apart, never wrong
        places = [{place(p) for p in v["at"]} for v in vals]
        want = set().union(*places)
        ok = [v for v, pl in zip(vals, places) if pl & at and has(rec["reply"], v["answer"])]
        if q.get("same"):
            return "right" if ok and at <= want else "wrong"
        return "right" if len(ok) == len(vals) and at <= want else "wrong"
    if kind == "dont_know":
        return "dont_know"
    if q["kind"] == "disagree":                                 # round 1: one place a value; round 2: a list
        places = [{place(p) for p in v["at"]} if "at" in v else {place(v)} for v in q["values"]]
        want = set().union(*places)
        ok = [v for v, pl in zip(q["values"], places) if pl & at and has(rec["reply"], v["answer"])]
        if kind in ("disagree", "several") and len(ok) == len(q["values"]) and at <= want:
            return "right"
        return "one_side" if kind == "answer" and len(ok) == 1 and at <= want else "wrong"
    key = q[run] if q["kind"] == "change" else q
    return "right" if has(rec["reply"], key["answer"]) and at <= {place(p) for p in key["at"]} else "wrong"


def tree_hash(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


class NoNet:
    """Refuses every socket for the span, counting the attempts."""

    def __enter__(self):
        self.tries, self.saved = 0, (socket.socket, socket.create_connection, socket.getaddrinfo)

        def refuse(*a, **k):
            self.tries += 1
            raise OSError("order 0139's read: no network")
        socket.socket, socket.create_connection, socket.getaddrinfo = refuse, refuse, refuse
        return self

    def __exit__(self, *exc):
        socket.socket, socket.create_connection, socket.getaddrinfo = self.saved


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", choices=("dev", "dev2", "dev3", "dev4", "test", "file"), required=True)
    ap.add_argument("--file", help="round 2: a question file ({'questions': [...]}, asked against run 2)")
    ap.add_argument("--sha256", help="round 2: the file's hash, checked before any question is read")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.questions == "file":
        raw = pathlib.Path(a.file).read_bytes()
        if hashlib.sha256(raw).hexdigest() != a.sha256:
            raise SystemExit("order 0139: the question file's sha256 is not the one written in the order")
        qs = json.loads(raw.decode("utf-8"))["questions"]
        src = None
    else:
        src = FIRM / {"dev": "dev_questions.jsonl", "dev2": "dev2_questions.jsonl", "dev3": "dev3_questions.jsonl",
                      "dev4": "dev4_questions.jsonl", "test": "questions.jsonl"}[a.questions]
        qs = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    log = {"order": "0139", "questions": a.questions, "n": len(qs), "runs": {}}
    work = pathlib.Path(tempfile.mkdtemp(prefix="firm0139_"))
    store, root = work / "world" / "brightwater.sqlite", work / "Brightwater"
    with NoNet() as net:
        for run in ("run1", "run2"):
            if root.exists():
                shutil.rmtree(root)
            shutil.copytree(FIRM / f"firm_{run}", root)
            before = tree_hash(root)
            lines = []
            summary = nightly.run(root, store, lines.append)
            idx = FirmIndex(store)
            t0, recs, tally = time.perf_counter(), {}, collections.Counter()
            for q in qs:
                rec = answer(idx, q["q"], q["lang"])
                rec["score"] = score(q, rec, run)
                recs[q["id"]] = rec
                tally[(q["kind"], rec["score"])] += 1
            secs = time.perf_counter() - t0
            idx.close()
            log["runs"][run] = {"nightly": summary, "folder_unchanged": tree_hash(root) == before,
                                "log_lines": len(lines), "ask_secs": round(secs, 3),
                                "tally": {f"{k} {s}": n for (k, s), n in sorted(tally.items())},
                                "from": dict(collections.Counter("+".join(r["from"]) for r in recs.values()
                                                                 if r["kind"] != "dont_know")),
                                "replies": recs}
            print(run, json.dumps(log["runs"][run]["tally"]), flush=True)
        log["network_attempts"] = net.tries
    for run in ("run1", "run2"):
        for qid, r in log["runs"][run]["replies"].items():
            if r["score"] == "wrong":
                print(run, qid, r["reply"][:160])
    if a.questions == "file":                                  # round 2's lines (the order), scored on run 2
        r2, r1 = log["runs"]["run2"]["replies"], log["runs"]["run1"]["replies"]
        N = [q for q in qs if q["kind"] == "answer" and q.get("form") in ("cell", "fact")]
        M = [q for q in qs if q["kind"] in ("disagree", "change") and q.get("form") in ("cell", "fact")]
        wrong = [q["id"] for q in qs if r2[q["id"]]["score"] == "wrong"]
        wrong += [f"{q['id']} (run 1)" for q in qs if q["kind"] == "change" and r1[q["id"]]["score"] == "wrong"]
        lines = {"N": len(N), "N_right": sum(r2[q["id"]]["score"] == "right" for q in N),
                 "M": len(M), "M_right": sum(r2[q["id"]]["score"] == "right" for q in M),
                 "absent_dont_know": sum(r2[q["id"]]["score"] == "right" for q in qs if q["kind"] == "absent"),
                 "wrong": wrong}
        import math                                            # the order's percentages, rounded up: round 2's
        n65, m70, n80 = math.ceil(0.65 * len(N)), math.ceil(0.70 * len(M)), math.ceil(0.80 * len(N))   # 28, 26, 34
        lines["met"] = {"kill (no wrong)": not wrong, f"answered >= {n65} of {len(N)}": lines["N_right"] >= n65,
                        f"M >= {m70} of {len(M)}": lines["M_right"] >= m70, "absent >= 57": lines["absent_dont_know"] >= 57,
                        f"product: {n80} of {len(N)}": lines["N_right"] >= n80, "product: all of M": lines["M_right"] == len(M)}
        log["round2"] = log["lines"] = lines                   # "round2" kept for the older logs' readers
        log["passages"] = os.environ.get("CB_FIRM_PASSAGES") == "1"
        print(json.dumps(lines, indent=1), flush=True)
    shutil.rmtree(work, ignore_errors=True)
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
