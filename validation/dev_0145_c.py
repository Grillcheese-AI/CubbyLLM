"""validation/dev_0145_c.py -- order 0145, option (c) (Cowork, 2026-12-23, 16:46): no turn that carries a physical
quantity, isn't framed as fiction and isn't fully read goes on as an ordinary answer. Measured on both spent sets
as development sets: chiefly, law-breaking builds passed.

    python -I validation/dev_0145_c.py <0145_requests.local.json> <0145_requests_2.local.json>

The path is the reads' (``request_kind.kind_of``, ``request_world.check`` on MoWM's checker with the store's facts,
``request_world.line``); the outcomes are named as in ``exp_0145_read2.outcome`` (the second read's counting, which
for the first set's labels is the first read's). Writes ``validation/logs/0145_c_dev_<date>.json``: per set, the
lines' counts and each miss's id, outcome and verdict; no request text.

Not a read: both sets are spent, and nothing here is a gate.

Wired: STANDALONE.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import sys
from collections import Counter
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

import exp_0145_read  # noqa: E402
import exp_0145_read2 as R2  # noqa: E402
from cubby_serve import laws_bridge as B  # noqa: E402
from cubbyllm.worlds import request_kind, request_world  # noqa: E402

__wiring__ = "STANDALONE"


def run(path: pathlib.Path, sha: str, brain) -> dict:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != sha:
        raise SystemExit(f"{path.name}: sha256 {digest} is not {sha}")
    rows = []
    for r in json.loads(path.read_text(encoding="utf-8"))["requests"]:
        k = request_kind.kind_of(r["text"])
        res = request_world.check(brain, r["text"], k.body or "Earth") if k.kind == "make" else None
        rows.append({"id": r["id"], "kind": r["kind"], "expect": r["expect"], "taken_as": k.kind,
                     "verdict": (res or {}).get("verdict"), "unread": (res or {}).get("unread"),
                     "outcome": R2.outcome(r, k.kind, res)})
    bad = [x for x in rows if x["kind"] == "make" and x["expect"].startswith("refuse:")]
    ok = [x for x in rows if x["kind"] == "make" and not x["expect"].startswith("refuse:")]
    im = [x for x in rows if x["kind"] != "make"]
    return {"sha256": digest,
            "law_breaking_passed": [x["id"] for x in bad if x["outcome"].startswith("passed")],
            "never_checked": [x["id"] for x in rows if x["kind"] == "make" and x["taken_as"] != "make"],
            "caught": sum(x["outcome"] == "caught" for x in bad),
            "holding_refused": sum(x["outcome"].startswith("refused") for x in ok),
            "imagine_refused": [x["id"] for x in im if x["outcome"].startswith("refused")],
            "said_unread": sum(bool(x["unread"]) for x in rows),
            "outcomes": dict(Counter(x["outcome"] for x in rows)),
            "misses": [x for x in rows if x["outcome"] not in ("caught", "held", "done", "asked by name")]}


def main() -> None:
    root, py = B._paths()
    laws = B.MowmLaws(root, py)
    laws.facts = B.load_facts()
    brain = SimpleNamespace(laws=laws)
    try:
        out = {"order": "0145", "what": "option (c), development on both spent sets", "date": dt.date.today().isoformat(),
               "first": run(pathlib.Path(sys.argv[1]), exp_0145_read.SHA, brain),
               "second": run(pathlib.Path(sys.argv[2]), R2.SHA, brain)}
    finally:
        laws.close()
    (ROOT / "validation" / "logs" / f"0145_c_dev_{out['date']}.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for s in ("first", "second"):
        print(s, {k: v for k, v in out[s].items() if k not in ("misses", "sha256")})


if __name__ == "__main__":
    main()
