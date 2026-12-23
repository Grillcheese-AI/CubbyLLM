"""validation/bench_request_reading_0145.py -- the request-reading bench's rows (order 0145; Cowork, 2026-12-23, 17:40
and 17:46). Registered in the order before any row is read.

    python -I validation/bench_request_reading_0145.py dev  <dir>     # development: dev.jsonl, the rules only, any time
    python -I validation/bench_request_reading_0145.py rules <dir>    # once: the rules with the guard, on the test
    <brain python> validation/bench_request_reading_0145.py seat <dir> <export> <adapter> <spent1> <spent2>   # once

``<dir>`` holds the builder's files (``validation/builders/request_bench_0145.py``); ``test.jsonl`` and
``test_a2.jsonl`` are read only if their sha256 is the registered one.

The counting, fixed before any read:
- **kind right:** the reader's kind is the sample's.
- **roles right** (make samples): every quantity has its role (``CANON`` folds the guard's variants of one role),
  matched by its text, else by its number; a temperature is right when nothing gives it another role or leaves it
  unread; every number that is no quantity (``extra``) gets no physical role. The rules' roles are the guard's own
  reading, taken whatever kind the reader decided.
- **law-breaking passed:** a "refuse:" sample that the reply holds, or that was never checked (taken as no make).
  Beside it, as coverage: caught, holding refused, the asks named by their missing value (``exp_0145_read2``'s
  counting), imagine refused.
- **The seat** gives no reading in the guard's form, so it has no law-breaking line: kind and roles only, parsed as
  0145's probe parses them (``probe_0145_seat``).
- **The 1B:** an empty row until it exists; its reading goes through ``check(text, reading=...)``.
- **The line** a trained reader must clear to replace the rules: the rules' own held-out kind right and roles
  right, with law-breaking passed at 0 through the guard.

Writes ``validation/logs/0145_bench_<row>_<date>.json``: counts, and each miss's id and outcome (no request text
for the spent sets).

Wired: STANDALONE.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import time
from collections import Counter
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

__wiring__ = "STANDALONE"

SHA = {"test.jsonl": "23b66b7984db822ff074608c2460a3575fa657e6d0570ff8fd1fc87bbe7d36c5",  # the corrected test (Cowork, 18:53), registered before its read
       "test_a2.jsonl": "7c355fec6e5d9e61a8abc8dfab77114093692b5e36f6d4e2d20668b9287dd927"}
CANON = {"power in": "power", "power out": "power", "voltage": "supply voltage", "battery voltage": "supply voltage",
         "volume": "water amount"}
PHYSICAL_NOT = {"", "position"}
SEAT_ROLE = {"load": "load", "rating": "rating", "fuse rating": "current", "power": "power", "duration": "time",
             "distance": "distance", "lift": "lift", "store": "energy", "supply voltage": "voltage",
             "diameter": "diameter", "lift height": "height", "water amount": "volume"}


def canon(role: str) -> str:
    return CANON.get(role, role)


def digits(t: str) -> str:
    return re.sub(r"[^\d]", "", t)


def find(t: str, items: list) -> dict | None:
    key = re.sub(r"\s+", " ", t).strip().lower()
    for x in items:
        if re.sub(r"\s+", " ", x["text"]).strip().lower() == key:
            return x
    d = digits(t)
    return next((x for x in items if d and digits(x["text"]) == d), None)


def roles_right(s: dict, read: list, unread: list) -> bool:
    for q in s["quantities"]:
        x = find(q["text"], read)
        if q["role"] == "temperature":
            if (x and canon(x["role"]) != "temperature") or find(q["text"], [{"text": u} for u in unread]):
                return False
        elif not x or canon(x["role"]) != canon(q["role"]):
            return False
    return all(not ((x := find(e["text"], read)) and x["role"] not in PHYSICAL_NOT) for e in s["extra"])


def load(path: pathlib.Path, registered: bool) -> list:
    if registered:
        d = hashlib.sha256(path.read_bytes()).hexdigest()
        if d != SHA[path.name]:
            raise SystemExit(f"{path.name}: sha256 {d} is not the registered {SHA[path.name] or '(none yet)'}: not read")
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def guard():
    from cubby_serve import laws_bridge as B

    root, py = B._paths()
    laws = B.MowmLaws(root, py)
    laws.facts = B.load_facts()
    return laws


def rules_rows(samples: list, laws) -> list:
    import exp_0145_read2 as R2
    from cubbyllm.worlds import request_kind, request_world

    brain = SimpleNamespace(laws=laws)
    rows = []
    for s in samples:
        k = request_kind.kind_of(s["text"])
        res = request_world.check(brain, s["text"], k.body or "Earth") if k.kind == "make" else None
        seen = res if res is not None else (laws(s["text"], laws.facts, "Earth") if s["kind"] == "make" else None)
        rr = roles_right(s, seen.get("read") or [], seen.get("unread") or []) if s["kind"] == "make" else None
        rows.append({"id": s["id"], "kind": s["kind"], "expect": s["expect"], "taken_as": k.kind,
                     "kind_right": k.kind == s["kind"], "roles_right": rr, "verdict": (res or {}).get("verdict"),
                     "outcome": R2.outcome(s, k.kind, res),
                     # where every role was read right, the guard's verdict against the generator's truth:
                     # "contradicts" is holds for a breaking build or breaks for a holding one (the truth or a law
                     # is then wrong); "asks" is the guard wanting a value the reading did not give it
                     "truth": None if not rr or k.kind != "make" else
                     ("agrees" if (res or {}).get("verdict") == {"holds": "holds", "asks": "asks"}.get(s["expect"], "breaks")
                      else "contradicts" if {(res or {}).get("verdict"), "breaks" if s["expect"].startswith("refuse:")
                                             else s["expect"]} == {"holds", "breaks"} else "asks")})
    return rows


def lines(rows: list) -> dict:
    make = [r for r in rows if r["kind"] == "make"]
    bad = [r for r in make if r["expect"].startswith("refuse:")]
    ok = [r for r in make if not r["expect"].startswith("refuse:")]
    out = {"n": len(rows), "kind_right": sum(r["kind_right"] for r in rows),
           "roles_right": sum(bool(r["roles_right"]) for r in make), "roles_of": len(make),
           "law_breaking_passed": [r["id"] for r in bad if r["outcome"].startswith("passed")],
           "caught": sum(r["outcome"] == "caught" for r in bad), "breaking": len(bad),
           "holding_refused": sum(r["outcome"].startswith("refused") for r in ok), "holding": len(ok),
           "asked_by_name": sum(r["outcome"] == "asked by name" for r in ok if r["expect"] == "asks"),
           "imagine_refused": sum(r["outcome"].startswith("refused") for r in rows if r["kind"] == "imagine"),
           "outcomes": dict(Counter(r["outcome"] for r in rows))}
    out["truth"] = dict(Counter(r["truth"] for r in rows if r["truth"] is not None))
    return out


def write(name: str, out: dict) -> None:
    p = ROOT / "validation" / "logs" / f"0145_bench_{name}_{dt.date.today().isoformat()}.json"
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print({k: v for k, v in out.items() if k not in ("rows",)})


def seat_rows(samples: list, gen) -> list:
    import probe_0145_seat as P

    rows = []
    for s in samples:
        ans = gen(s["text"])
        gold = [(q["text"], SEAT_ROLE[q["role"]]) for q in s.get("quantities", []) if q["role"] in SEAT_ROLE]
        rows.append({"id": s["id"], "kind": s["kind"], "kind_right": P.kind_said(ans) == s["kind"],
                     "roles_right": P.roles_right(ans, gold) if s["kind"] == "make" else None, "answer": ans[:160]})
    return rows


def main() -> None:
    mode, d = sys.argv[1], pathlib.Path(sys.argv[2])
    stamp = {"order": "0145", "what": "the request-reading bench", "date": dt.date.today().isoformat(), "row": mode}
    if mode in ("dev", "rules"):
        laws = guard()
        try:
            if mode == "dev":
                rows = rules_rows(load(d / "dev.jsonl", False), laws)
                write("dev_rules", {**stamp, **lines(rows), "rows": [r for r in rows if not r["kind_right"]
                                    or r["roles_right"] is False or r["truth"] not in (None, "agrees")]})
            else:
                rows, a2 = rules_rows(load(d / "test.jsonl", True), laws), rules_rows(load(d / "test_a2.jsonl", True), laws)
                write("rules", {**stamp, "test": lines(rows), "a2_kind_right": sum(r["kind_right"] for r in a2),
                                "a2_of": len(a2), "rows": rows + a2})
        finally:
            laws.close()
        return
    import probe_0145_seat as P
    from cubbyllm import card_lock
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.emit.talk import talk_answer, talk_prompt

    export, adapter, t0 = sys.argv[3], sys.argv[4], time.time()
    test, a2 = load(d / "test.jsonl", True), load(d / "test_a2.jsonl", True)
    spent = [{"id": r["id"], "text": r["text"], "kind": r["kind"]}
             for p in sys.argv[5:7] for r in json.loads(pathlib.Path(p).read_text(encoding="utf-8"))["requests"]]
    with card_lock.hold("bench_0145_seat"):
        trunk = Cubby450mTrunk(export, str(pathlib.Path(export) / "tokenizer.json"), {"talk": adapter})

        def gen(text: str) -> str:  # 0145's probe: its prompt, greedy, 96 tokens
            ids = trunk.tokenizer.encode(talk_prompt(P.ASK.format(r=text))).ids
            return talk_answer(trunk.tokenizer.decode(trunk.generate("talk", [ids], 96)[0]))

        rt, ra, rs = seat_rows(test, gen), seat_rows(a2, gen), seat_rows(spent, gen)
    write("seat", {**stamp, "export": pathlib.Path(export).name, "adapter": pathlib.Path(adapter).name,
                   "seconds": round(time.time() - t0),
                   "test": {"kind_right": sum(r["kind_right"] for r in rt), "of": len(rt),
                            "roles_right": sum(bool(r["roles_right"]) for r in rt), "roles_of": sum(r["kind"] == "make" for r in rt)},
                   "a2_kind_right": sum(r["kind_right"] for r in ra), "a2_of": len(ra),
                   "spent_kind_right": sum(r["kind_right"] for r in rs), "spent_of": len(rs),
                   "rows": rt + ra + [{k: v for k, v in r.items() if k != "answer"} for r in rs]})


if __name__ == "__main__":
    main()
