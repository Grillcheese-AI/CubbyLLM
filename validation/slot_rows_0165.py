"""validation/slot_rows_0165.py -- order 0165 item 0: the rows of every read that ended in an unknown slot.

From the logs only (no read): every row file (`*.jsonl`, not a history or a vault; `_` scratch left out) whose name
is dated from 2026-12-25 on (the day of 0158's reads), its last row per id, and the rows whose record names
``emit_error: unknown slot``; by read, and by the row id's family and the slot named. ``--texts`` keeps up to six
questions a family (for a local file only: the sets' texts stay out of a committed log); ``--questions`` adds, per
question, its outcome in every read of it.

    python validation/slot_rows_0165.py <logs dir> [<logs dir> ...] <out.json> [--texts]
"""
import argparse
import collections
import json
import pathlib
import re

__wiring__ = "STANDALONE"
SLOT = re.compile(r"unknown slot ((?:\$[A-Z]+\d+(?:, )?)+)")
DATED = re.compile(r"_(2026-12-2[5-9]|2026-12-3[01]|2027-)")


def outcome(r: dict) -> str:
    rec = r.get("rec") or {}
    m = SLOT.search(json.dumps(r, ensure_ascii=False))
    return "slot" if m else (rec.get("reason") or ("answer" if rec.get("answer") else "none"))


def scan(dirs, texts=False) -> dict:
    reads, fam, said, per_q = [], collections.Counter(), collections.defaultdict(set), collections.defaultdict(list)
    for d in dirs:
        for f in sorted(pathlib.Path(d).glob("*.jsonl")):
            if ".history." in f.name or ".vault." in f.name or f.name.startswith("_") or not DATED.search(f.name):
                continue
            rows = {}
            for line in open(f, encoding="utf-8", errors="replace"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                rows[r.get("id") or f"{r.get('claim')}:{r.get('i')}"] = r     # a resumed read keeps its last row
            n = 0
            for k, r in rows.items():
                m = SLOT.search(json.dumps(r, ensure_ascii=False))
                if r.get("text"):
                    per_q[r["text"]].append(outcome(r))
                if m:
                    n += 1
                    key = (re.sub(r"_\d+$", "", str(k)), m.group(1))
                    fam[key] += 1
                    said[key].add(r.get("text") or "")
            reads.append({"file": f.name, "rows": len(rows), "slot_rows": n})
    slot_q = {t: v for t, v in per_q.items() if "slot" in v}
    return {"reads": len(reads), "rows": sum(r["rows"] for r in reads), "slot_rows": sum(r["slot_rows"] for r in reads),
            "reads_with_slot_rows": sum(1 for r in reads if r["slot_rows"]),
            "questions": len(per_q), "slot_questions": len(slot_q),
            "slot_in_every_read": sum(all(x == "slot" for x in v) for v in slot_q.values()),
            "slot_questions_with_a_digit_or_ordinal": sum(bool(re.search(r"\d|\b[IVX]{2,4}\b", t)) for t in slot_q),
            "by_read": [r for r in reads if r["slot_rows"]],
            "by_family_and_slot": [{"family": f, "slot": s, "rows": n, **({"texts": sorted(said[(f, s)])[:6]} if texts else {})}
                                   for (f, s), n in fam.most_common()],
            **({"by_question": {t: dict(collections.Counter(v)) for t, v in slot_q.items()}} if texts else {})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--texts", action="store_true")
    a = ap.parse_args(argv)
    rep = {"what": "order 0165 item 0: rows of every read dated 2026-12-25 on that ended in 'emit_error: unknown slot'",
           **scan(a.paths[:-1], a.texts)}
    pathlib.Path(a.paths[-1]).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: rep[k] for k in ("reads", "rows", "slot_rows", "reads_with_slot_rows", "questions", "slot_questions",
                               "slot_in_every_read", "slot_questions_with_a_digit_or_ordinal")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
