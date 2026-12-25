"""After order 0159 (Cowork's 12:15 note, before order 0160): does a real turn reach the always-on time check with every
flag off, on an event named as a noun? 40 spent rows: the 10 people of the 320's `unseen_06` ("What is the
birthplace of X?", as asked), and the same 10 in three made wordings of the date of birth ("What is X's birthday?",
"When is X's birthday?", "What is X's date of birth?"). Read with the served preset and **no flag on**
(`CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT`, `CB_PLACE_RELATION` all unset), each turn keeping what the time check read
(`bench_fr_0159.record_time_reads`; empty where the turn never reached it).

    python -I validation/probe_noun_0159.py build <the 320's set.jsonl> <out dir>
    python validation/probe_noun_0159.py read --set <out dir>/set.jsonl --out validation/logs/probe0159_noun_<date>.jsonl

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))

__wiring__ = "STANDALONE"

WORDINGS = {"birthday_what": "What is {S}'s birthday?", "birthday_when": "When is {S}'s birthday?",
            "dob_possessive": "What is {S}'s date of birth?"}


def build(acc: str, out: str) -> pathlib.Path:
    import fr_birth_set_0159 as F
    import loop_wrongs_0150 as L
    st = L.Store()
    src = [json.loads(x) for x in open(acc, encoding="utf-8")]
    people = [r for r in src if r["id"].startswith("unseen_06_")]
    assert len(people) == 10, len(people)
    rows = []
    for r in people:
        rows.append({**r, "id": f"birthplace_{r['id'][-3:]}", "cls": "birthplace"})
        truth = L.a_fits(st, "r_birth", r["qid"], r["subj"], 569)
        for cls, w in WORDINGS.items():
            rows.append({**r, "id": f"{cls}_{r['id'][-3:]}", "cls": cls, "pid": "P569", "truth": truth or None,
                         "held": F.held(st, r["qid"], 569), "wording": w, "text": w.replace("{S}", r["subj"])})
    os.makedirs(out, exist_ok=True)
    p = pathlib.Path(out) / "set.jsonl"
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    print(len(rows), "rows", sum(x["truth"] is None for x in rows), "with no one-item truth;", p,
          "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return p


def read(set_path: str, out: str) -> None:
    import bench_fr_0159 as R
    import bench_loop_wrongs_0150 as B
    from bench_tier_0155 import FLAGS
    B.SET_SHA = hashlib.sha256(pathlib.Path(set_path).read_bytes()).hexdigest()     # a spent set: recorded, not checked
    for k in FLAGS:
        os.environ.pop(k, None)                                                  # the served preset, no flag on
    R.record_time_reads()
    B.run(set_path, out, "served")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("acc")
    b.add_argument("out")
    r = sub.add_parser("read")
    r.add_argument("--set", required=True)
    r.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "build":
        build(a.acc, a.out)
    else:
        read(a.set, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
