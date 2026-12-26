"""Order 0153: the acceptance set for the subject -- 0150's A sampler (`loop_wrongs_0150.build_a`: six classes of 40,
people's place and date of birth, each name the label of exactly one item in the store), salted, with 0150's people
left out.

Candidates are taken in the order of SHA-256 of `<salt>:<class>:<Q-id>` (0150's was `0150:`). A person 0150 asked
about is never a candidate. The title class's labels whose title word is a name are marked by eye before the read, as
in 0150, and reported with and without; none is removed.

    python -I validation/builders/subject_set_0153.py <sitelinked pages.jsonl> <0150 set.jsonl> <out dir> --salt <salt>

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
import loop_wrongs_0150 as L  # noqa: E402
import namesakes_0153 as N  # noqa: E402

__wiring__ = "STANDALONE"

# Marked by eye before the read (Code C, 2026-12-24, on the set built with cw0153-99f2247106d63fdc), as in 0150: the
# title class's labels whose title word is a name, not a title. Reported with and without them; none removed.
TITLE_IS_NAME = {"Q885547": "Sultan ibn Ahmad", "Q2364774": "Sultan Jahan Ier de Bhopal"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("set_0150")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    a = ap.parse_args(argv)
    met = {q["qid"] for q in map(json.loads, open(a.set_0150, encoding="utf-8")) if q["part"] == "A"}
    L.order = lambda cls, qid: hashlib.sha256(f"{a.salt}:{cls}:{qid}".encode()).hexdigest()   # the salted shuffle
    cand = {k: [c for c in v if c[0] not in met] for k, v in L.scan(a.src).items()}
    print({f"{k}:{lang}": len(v) for (k, lang), v in sorted(cand.items())}, len(met), "people 0150 asked", flush=True)
    st = L.Store()
    rows = L.build_a(st, cand)
    for r in rows:
        r["id"] = r["id"].replace("a_", "s_", 1)
        r["namesakes"] = N.count(st, r["subj"], int(r["pid"][1:]))   # Cowork, 2026-12-24 (item 3): the name, counted
        if r["cls"] == "title":
            r["title_is_name"] = r["qid"] in TITLE_IS_NAME
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    titles = [(r["qid"], r["subj"]) for r in rows if r["cls"] == "title"]
    print(len(rows), "questions;", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    print("the title class, to mark by eye:", titles)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
